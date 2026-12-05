"""Pure-integer fixed-point golden model for the deployed SVC-RBF.

NO FLOATS in the inference path. All constants are integers loaded from exported
.mem files / formats.json. Rounding and saturation rules are defined here and
must be reproduced bit-exactly by the VHDL RTL.

Rules:
  - All right shifts are arithmetic floor shifts (x >> s); VHDL uses srl/sra
    equivalent on two's-complement signed vectors (arithmetic shift right).
  - Rounding to nearest (half up) is explicit: (x + (1 << (s-1))) >> s.
  - Saturation clamps to the signed two's-complement range of the given width.
  - exp LUT uses linear interpolation with an explicit rounding constant.
"""
import numpy as np

def sat(x, bits):
    lo = -(1 << (bits-1)); hi = (1 << (bits-1)) - 1
    return max(lo, min(hi, int(x)))

def round_shift(x, s):
    """Round-to-nearest (half up for positive) arithmetic right shift."""
    return int(x + (1 << (s-1))) >> s if s > 0 else int(x)


class GoldenSVC:
    def __init__(self, formats, mean_q, inv_scale_q, sv_q, dual_q,
                 intercept_q, threshold_q, lut_q):
        self.f = formats
        self.mean_q = [int(v) for v in mean_q]
        self.inv_scale_q = [int(v) for v in inv_scale_q]
        self.sv_q = [[int(v) for v in row] for row in sv_q]
        self.dual_q = [int(v) for v in dual_q]
        self.intercept_q = int(intercept_q)
        self.threshold_q = int(threshold_q)
        self.lut_q = [int(v) for v in lut_q]

    def infer(self, raw_q, debug=False):
        F = self.f
        sh_scaled = F['shift_scaled']; scaled_bits = F['scaled_bits']
        scaled = []
        for j in range(F['n_features']):
            diff = int(raw_q[j]) - self.mean_q[j]          # Q8.8 - Q8.8
            prod = diff * self.inv_scale_q[j]              # Q14.18
            scaled.append(sat(prod >> sh_scaled, scaled_bits))  # Q4.11
        acc = 0
        dbg = {'scaled': scaled, 'd2': [], 'kernel': [], 't': []}
        for i in range(F['n_sv']):
            s2 = 0
            for j in range(F['n_features']):
                d = scaled[j] - self.sv_q[i][j]
                s2 += d * d                                # units 2^-22
            s2 = sat(s2, F['d2_bits'])
            tq = sat((F['gamma_mult'] * s2) >> F['shift_t'], F['t_bits'])  # Q4.12
            tq = max(0, min(F['lut_max_index_q'], tq))
            idx = tq >> F['lut_shift']
            frac = tq & F['lut_mask']
            l0 = self.lut_q[idx]
            l1 = self.lut_q[min(idx+1, len(self.lut_q)-1)]
            kq = l0 + round_shift((l1-l0)*frac, F['lut_shift'])
            kq = max(0, min(F['kernel_one'], kq))
            acc += self.dual_q[i] * kq                      # Q8.24
            if debug and i < 20:
                dbg['d2'].append(s2); dbg['kernel'].append(kq); dbg['t'].append(tq)
        acc += self.intercept_q
        decision_q = sat(acc, F['acc_bits'])
        bit = 1 if decision_q > self.threshold_q else 0
        return decision_q, bit, (dbg if debug else None)
