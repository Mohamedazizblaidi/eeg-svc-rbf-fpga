# Phase 2 frozen pruning protocol (written before test-set evaluation)

Research flag only. Never a diagnosis, not a medical device.

1. All pruning choices are made with grouped CV on the 102 train+validation subjects only
   (StratifiedGroupKFold, 5 folds, shuffle, seed 42, subject IDs as groups). The 19 test subjects
   are not used for fitting, selecting, threshold choice, margin choice or pruning decisions.
2. Unacceptable degradation rule, fixed before any test result is read:
   a variant is unacceptable if its grouped-CV ROC-AUC is lower than the deployed grouped-CV
   ROC-AUC by more than one standard error of the deployed grouped-CV ROC-AUC across folds
   (SE = fold SD / sqrt(5)), OR its grouped-CV balanced accuracy drops by more than one standard
   error of the deployed grouped-CV balanced accuracy across folds.
   Only variants passing this rule are eligible for the 70 percent size-reduction target.
3. Size target: at least 70 percent reduction in parameter bytes versus the deployed model
   (12051 bytes, from software_outputs/EXPORT_REPORT.md, computed again in this script from the
   exported .mem files).
4. Test subjects are evaluated once, after all choices and the rule above are frozen. No further
   choice is made from test results.
5. The deployed model, its constants, the golden model and the existing expected vectors are not
   modified. Variant constants are written only under experiments/pruning/.
6. Cycles per vector for A and B are computed from the FSM formula
   1 + k + (k+1) + m*(G+2) + 1 with G = ceil(k/N_LANES), k = feature count, m = support-vector
   count. At least two variants are confirmed by GHDL simulation.
7. No Vivado tool or Vivado number is used or cited.
