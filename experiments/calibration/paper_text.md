Calibration on 19 test subjects is weak: bootstrap intervals are wide and every figure here must be read as illustrative only.

| Method | Brier | ECE-5 | ECE-10 |
|---|---:|---:|---:|
| uncalibrated_sigmoid | 0.2033 | 0.1613 | 0.2641 |
| platt | 0.2133 | 0.0690 | 0.3029 |
| isotonic | 0.2468 | 0.2608 | 0.3135 |

Abstention margin chosen on out-of-fold training predictions for 80% coverage: 0.2880 real units, integer 4831838 in Q8.24. Test coverage 0.895, abstention rate 0.105, accuracy on kept subjects 0.706 with 95% CI [0.412, 0.882]. In hardware this is one absolute-difference comparator against the margin in addition to the existing threshold comparator. No VHDL was changed.
