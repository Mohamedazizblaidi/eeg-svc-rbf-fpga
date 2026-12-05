"""Compute which saturation stages are reachable from the input domain."""
import json
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hw", "verify"))
from rtl_emulator import load_mem  # noqa: E402
fmt = json.load(open(os.path.join(ROOT, "hw", "vectors", "formats.json"), encoding="utf-8"))
mean = load_mem("mean.mem"); inv = load_mem("inv_scale.mem")
dual = load_mem("dual.mem"); lut = load_mem("exp_lut.mem")
sv_flat = load_mem("sv.mem")
dmax = 32767 - (-32768)
d2max = dmax * dmax
s2max = 60 * d2max
tmax = (fmt["gamma_mult"] * s2max) >> fmt["shift_t"]
kmax = max(lut)
pmax = max(abs(x) for x in dual) * kmax
amax = 60 * pmax
info = dict(max_feature_diff=dmax, max_d2=d2max, max_s2_60_features=s2max,
            limit_s2_sat40=(1 << 39) - 1, s2_sat40_reachable=s2max >= (1 << 39),
            max_t_from_max_s2=tmax, t_sat17_limit=(1 << 16) - 1,
            t_sat17_reachable=tmax > (1 << 16) - 1,
            max_kernel=kmax, kernel_clip_limit=fmt["kernel_one"],
            kernel_clip_reachable=kmax > fmt["kernel_one"],
            max_abs_dual=max(abs(x) for x in dual), max_product=pmax,
            max_acc_60=amax, acc_48_limit=(1 << 47) - 1,
            acc_48_overflow_reachable=amax > (1 << 47) - 1)
for k, v in info.items():
    print(f"{k}={v}")
json.dump(info, open(os.path.join(ROOT, "tb_extra", "saturation_bounds.json"), "w"), indent=2)
