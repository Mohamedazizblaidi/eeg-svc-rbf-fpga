"""rtl_emulator.py -- bit-exact software model of the deployed VHDL SVC-RBF core.

Research flag only -- never a diagnosis, not a medical device.

This is NOT the golden model. It mirrors the RTL operation-by-operation,
including every fixed-point width, saturation and the two bugs that were
found and fixed in simulation:

  * exp_lut:  frac == 0  -> k = LUT[idx]  (no interpolation path)
              rv >= 65536 -> k = 65536    (boundary must use >=, not >)
  * coef_mac: a fresh acc = 0 at the start of every vector

Run with:  python hw/verify/rtl_emulator.py
Requires only the Python standard library.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VEC = os.path.join(ROOT, "hw", "vectors")


def load_mem(name):
    with open(os.path.join(VEC, name), encoding="utf-8") as f:
        return [int(t) for t in f.read().split() if t]


def sat_signed(x, bits):
    hi = (1 << (bits - 1)) - 1
    lo = -(1 << (bits - 1))
    return lo if x < lo else hi if x > hi else x


def wrap_signed(x, bits):
    m = 1 << bits
    x &= m - 1
    return x - m if x >= (1 << (bits - 1)) else x


def exp_lut(t, lut, lut_shift=5, lut_max=65504, kernel_one=65536):
    """Mirror hw/rtl/exp_lut.vhd exactly (including both bug fixes)."""
    tc = 0 if t < 0 else (lut_max if t > lut_max else t)   # signed(T_W) clamp
    idx = tc >> lut_shift                                  # 0 .. 2047
    frac = tc & ((1 << lut_shift) - 1)                     # unsigned 0..31
    l0 = lut[idx]
    l1 = lut[min(idx + 1, len(lut) - 1)]
    if frac == 0:
        rv = l0                                            # explicit bypass
    else:
        diff = l1 - l0                                     # signed interpolation
        mul = diff * frac
        sh = (mul + (1 << (lut_shift - 1))) >> lut_shift   # arithmetic floor
        rv = l0 + sh
    if rv >= kernel_one:                                   # >=, not >
        return kernel_one
    if rv < 0:
        return 0
    return rv


def infer(raw, mean, inv, sv, dual, lut, n_features=60, n_sv=60):
    """Mirror hw/rtl/svc_rbf_infer.vhd datapath for one vector."""
    # scaler_stage: sat_signed((raw-mean)*inv >> 15, 16)
    scaled = []
    for j in range(n_features):
        diff = raw[j] - mean[j]                            # 25-bit signed
        prod = diff * inv[j]                               # 49-bit signed
        sh = prod >> 15                                    # arithmetic floor
        scaled.append(sat_signed(sh, 16))

    acc = 0                                                # 48-bit signed, PER VECTOR
    for i in range(n_sv):
        # sq_dist_mac lanes, summed (integer addition is associative)
        s2 = 0
        base = i * n_features
        for j in range(n_features):
            d = sat_signed(scaled[j] - sv[base + j], 17)    # 17-bit signed
            d2 = sat_signed(d * d, 34)                      # 34-bit signed
            s2 += d2
        s2 = sat_signed(s2, 40)                             # 40-bit D2 accumulator

        # t = gamma*s2 >> 30, saturate to 17-bit signed
        t = sat_signed((s2 * 4546) >> 30, 17)

        kq = exp_lut(t, lut)

        # coef_mac: kq is unsigned Q0.16, zero-extended to 18-bit signed;
        # product is 34-bit signed; acc is 48-bit signed (wraps, no saturation)
        p = sat_signed(dual[i] * kq, 34)
        acc = wrap_signed(acc + p, 48)

    # FINISH: add intercept in 48 bits, saturate, compare threshold
    total = wrap_signed(acc + (-30735621), 48)
    decision_q = sat_signed(total, 48)
    bit = 1 if total > -814237 else 0
    return decision_q, bit


def main():
    with open(os.path.join(VEC, "formats.json"), encoding="utf-8") as f:
        fmt = json.load(f)

    mean = load_mem("mean.mem")
    inv = load_mem("inv_scale.mem")
    dual = load_mem("dual.mem")
    lut = load_mem("exp_lut.mem")
    sv = load_mem("sv.mem")

    assert len(mean) == 60 and len(inv) == 60
    assert len(dual) == 60 and len(lut) == 2049
    assert len(sv) == 3600, f"sv.mem has {len(sv)} entries, expected 3600"

    vec_path = os.path.join(VEC, "edge_cases.txt")
    with open(vec_path, encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]

    mismatches = []
    for n, line in enumerate(lines):
        fields = line.split()
        if len(fields) != 63:
            raise ValueError(f"{vec_path}:{n + 1}: expected a label, q, bit, and 60 inputs")
        expected_q, expected_bit = int(fields[1]), int(fields[2])
        raw = [int(x) for x in fields[3:]]
        assert len(raw) == 60, f"vector {n}: got {len(raw)} features"
        got_q, got_bit = infer(raw, mean, inv, sv, dual, lut)
        if got_q != expected_q or got_bit != expected_bit:
            mismatches.append((n, got_q, got_bit, expected_q, expected_bit))

    total = len(lines)
    print(f"RTL-EMULATOR: vectors={total} mismatches={len(mismatches)}")
    for m in mismatches[:20]:
        print(f"  MISMATCH vec {m[0]}: got {m[1]}/{m[2]} "
              f"expected {m[3]}/{m[4]} diff={m[1]-m[3]}")
    if mismatches:
        print("RTL-EMULATOR: FAIL")
        return 1
    print("RTL-EMULATOR: PASS -- bit-exact over synthetic edge cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
