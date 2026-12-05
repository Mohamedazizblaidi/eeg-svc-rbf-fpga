# Phase 3 frozen calibration and abstention protocol

Research flag only. Never a diagnosis, not a medical device.

1. All calibration fits and the abstention margin are estimated only from out-of-fold predictions
   on the 102 train+validation subjects, using StratifiedGroupKFold (5 folds, shuffle, seed 42,
   subject IDs as groups). The deployed model is not refitted.
2. The 19 test subjects are evaluated once, after calibration and margin are frozen. No threshold,
   margin, bin count or method is chosen from test results.
3. Methods: uncalibrated sigmoid `expit(decision_function)`, Platt scaling (logistic regression on
   out-of-fold decision values), and isotonic regression on the same out-of-fold values.
4. Metrics: Brier score and expected calibration error with 5 and 10 equal-width probability bins,
   on test subjects. Bootstrap CIs use 2000 subject-level resamples with seed 42.
5. Abstention target coverage is fixed at 0.80 on out-of-fold training predictions: choose the
   largest margin m such that at least 80 percent of out-of-fold subjects have
   `abs(decision - threshold) >= m`. The threshold is the deployed threshold in real units,
   `threshold_q / 2**24`. This wording correction is made before any usable test result is
   accepted; the first run used margin 0 because the search started at 0 and selected the first
   qualifying value, and that run is discarded.
6. Report test coverage, abstention rate and accuracy on non-abstained subjects with CIs. Abstention
   means routing a subject to professional review; it is not a clinical recommendation.
7. The margin is exported as an integer in Q8.24 (`round(m * 2**24)`). No VHDL file is edited.
8. With 19 test subjects, all calibration and abstention numbers are weak; this must be stated with
   every result.
9. No Vivado tool or Vivado number is used or cited.
