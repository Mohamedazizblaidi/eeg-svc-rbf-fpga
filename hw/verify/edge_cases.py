"""edge_cases.py -- generate saturation/boundary vectors and check bit-exactness.

Research flag only -- never a diagnosis, not a medical device.

Uses the independent golden model (software_outputs/golden_reference.py) as the
reference and the RTL emulator (rtl_emulator.py) as the hardware model.
"""
import json
import os
import sys

from rtl_emulator import infer, load_mem, ROOT, VEC

sys.path.insert(0, os.path.join(ROOT, "software_outputs"))
from golden_reference import GoldenSVC  # noqa: E402


def build_vectors():
    """Return (name, raw_60) cases designed to hit saturations and boundaries."""
    cases = []
    z = [0] * 60
    cases.append(("all_zero", z))
    cases.append(("all_max", [819200] * 60))
    cases.append(("all_min", [-819200] * 60))
    cases.append(("alternating_extremes", [819200 if i % 2 == 0 else -819200 for i in range(60)]))
    cases.append(("single_huge_peak", [819200] + [0] * 59))
    cases.append(("ramp", [int(-819200 + i * (1638400 / 59)) for i in range(60)]))
    cases.append(("near_mean", [76560] * 60))
    cases.append(("mixed_small", [(-1) ** i * i * 13 for i in range(60)]))
    return cases


def main():
    with open(os.path.join(VEC, "formats.json"), encoding="utf-8") as f:
        fmt = json.load(f)
    mean, inv, dual, lut, sv = (load_mem(n) for n in
                                ("mean.mem", "inv_scale.mem", "dual.mem", "exp_lut.mem", "sv.mem"))
    sv_rows = [sv[i * 60:(i + 1) * 60] for i in range(60)]

    golden = GoldenSVC(fmt, mean, inv, sv_rows, dual,
                       fmt["intercept_q"], fmt["threshold_q"], lut)

    out_path = os.path.join(VEC, "edge_cases.txt")
    mismatches = 0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# name expected_q expected_bit 60 raw inputs\n")
        for name, raw in build_vectors():
            exp_q, exp_bit, _ = golden.infer(raw, debug=False)
            got_q, got_bit = infer(raw, mean, inv, sv, dual, lut)
            ok = (got_q == exp_q and got_bit == exp_bit)
            mismatches += (not ok)
            f.write(f"{name} {exp_q} {exp_bit} " + " ".join(str(v) for v in raw) + "\n")
            print(f"  {name:24s} hw={got_q}/{got_bit} golden={exp_q}/{exp_bit} "
                  f"{'OK' if ok else 'MISMATCH'}")

    print(f"EDGE-CASES: {len(build_vectors())} vectors, mismatches={mismatches}")
    print(f"EDGE-CASES: saved -> {out_path}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
