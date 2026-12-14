# Phase 1 — Historical Float vs Fixed-Point Study

This study was completed before the release cleanup. Its aggregate results are retained; the
per-subject decision table and participant-derived vectors are not included in the public tree.

## Protocol

Test membership was excluded from fitting and configuration selection. Sweeps used train and
validation data only; the held-out test set was evaluated once. The fixed decision was compared
against the float pipeline using the frozen model and fixed-point constants.

## Aggregate test results

| Model | ROC-AUC | 95% CI | Balanced accuracy | 95% CI |
|---|---:|---|---:|---|
| Float SVC | 0.7333 | [0.4778, 0.9359] | 0.7389 | [0.5178, 0.9167] |
| Fixed golden | 0.7444 | [0.4889, 0.9444] | 0.7389 | [0.5178, 0.9167] |

Both AUC intervals include 0.5; results from the small test set are not statistically conclusive.
Aggregate results and limitations are also summarized in `ml_project/reports/final_report.md`.

## Release note

Generated subject-level decisions, test vectors, and local console logs are intentionally not
distributed. The fixed-point constants and synthetic edge cases remain available for the public
hardware verification flow.
