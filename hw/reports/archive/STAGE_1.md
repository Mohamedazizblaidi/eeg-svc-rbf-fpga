# STAGE 1 — Historical Golden Fixed-Point Model and Export

Participant-level vectors, debug outputs and per-person results mentioned in this archived report
have been removed from the public working tree. Aggregate model and verification results remain.

## What was done
Float64 reference extraction and verification; exact decision-rule determination; pure-integer
golden model (`hw/python/golden.py`); range-based format selection on TRAIN subjects only;
fidelity over 121 subjects + 2000 perturbations + edge cases; export of weights package, .mem files,
formats, test vectors, debug file, FP64 references; storage comparison; reload-only verification.

## Files
Aggregate reports and model constants are retained in `software_outputs/` and `hw/vectors/`.
Participant-level vectors, FP64 per-subject outputs and debug dumps mentioned in the original
export are not included.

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
