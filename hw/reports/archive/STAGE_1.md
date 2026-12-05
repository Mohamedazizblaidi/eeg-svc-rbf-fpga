# STAGE 1 — Golden fixed-point model and export

## What was done
Float64 reference extraction and verification; exact decision-rule determination; pure-integer
golden model (`hw/python/golden.py`); range-based format selection on TRAIN subjects only;
fidelity over 121 subjects + 2000 perturbations + edge cases; export of weights package, .mem files,
formats, test vectors, debug file, FP64 references; storage comparison; reload-only verification.

## Files
`software_outputs/` (float_reference.json, float_verification.json, decision_rule.json, formats.json,
sv_scaled.npy, dual.npy, sv.mem, dual.mem, mean.mem, inv_scale.mem, exp_lut.mem, weights_pkg.vhd,
test_vectors.txt, fp64_reference_outputs.csv, EXPORT_REPORT.md, EXPORT_REPORT_data.json);
`hw/vectors/` copies + debug/first20_kernel_debug.txt; `hw/python/golden.py`, `hw/python/stage1.py`,
`hw/python/measure_ranges.py`; `hw/logs/stage1.log`; `hw/reports/EXPORT_REPORT.md`.

## How to run
`python hw/python/stage1.py` from this workspace (re-runnable, recreates its output folders).

## Results
n_SV=60; float64 max error 2.069e-13; t*=-0.048532334; fidelity max err 0.023604,
mean 0.005849, flips 0; test AUROC float 0.7333 /
fixed 0.7444; storage reduction 74.7%;
reload verification mismatches 0.

## Open issues
VHDL RTL, testbench, TCL and run_all are Stage 2+. No Vivado/timing/power numbers yet.
Research flag, never a diagnosis, not a medical device.
