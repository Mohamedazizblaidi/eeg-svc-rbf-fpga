# Regression list of fixed defects

Research flag only. Never a diagnosis, not a medical device.

| ID | Symptom | Root cause | Fix | Regression vector set |
|---|---|---|---|---|
| D1 | Exact self-match produced kernel 0 instead of 65536; decision accumulator short by 123,994,112 | XSim mis-resolved the 17-bit boundary conversion at `rv = 65536` | `frac=0` bypass and `>=` boundary branch in `exp_lut.vhd` | `tb_extra/vectors/edge.txt`, vectors labelled `sv_0` to `sv_59` |
| D2 | Vector 704 returned 545,200,186 instead of 9,758,984 (error = sum of 703 previous sums) | `coef_mac` accumulator cleared only on global reset, not per vector | Added `clr` input, driven at first SCALE cycle | `tb_extra/vectors/edge.txt` long sequence plus any multi-vector set, especially `random5000.txt` |

Both defects were found by comparing intermediate values against the golden model, not by final-output inspection.
