# Final Report — Subject-Level ADHD Classification from EEG

## 1. Project Overview

Goal: build the strongest scientifically valid classifier for ADHD vs Control from the supplied
19-channel EEG dataset, following `machine-learning-project.md`, with no subject leakage and
no test-set tuning. The authoritative readiness assessment (`dataset_assessment/`) classified
the data **CONDITIONALLY READY for subject-level research only**, and all of its "must fix
before ML" actions were completed before training (documentation supplied by the user; subject-level
aggregation; grouped validation; ID/row-order exclusion; confound control; small-N regularization).
No clinical claim is made.

## 2. Dataset

`Dataset/adhdata.csv` — 2,166,383 rows × 21 columns, 121 subjects (61 ADHD / 60 Control, ages
7–12), 19 EEG channels at 128 Hz, A1/A2 reference, visual-attention task (Shahed University,
DOI 10.21227/rzfh-zn36, CC BY). SHA-256 recorded in `config.yaml`.

## 3. Problem Definition

Binary classification at the **subject** level: `Class ∈ {ADHD, Control}`. ADHD coded 1.
Primary metric: **balanced accuracy**; secondary: ROC-AUC, F1, precision, recall, MCC, log loss,
Brier. Row-level classification was explicitly rejected as scientifically invalid.

## 4. Data Quality

Zero missing values; 45 exact duplicate rows (0.002%); no conflicting labels; quantized integer
values with extreme outliers (max 13,813) handled by robust/scale-free features rather than
deletion. Full details: `dataset_report.md`.

## 5. Leakage Analysis

Subject leakage is the dominant risk: thousands of autocorrelated rows per subject carry one label.
Controls: one aggregated row per subject; `ID` and row index excluded from features;
`StratifiedGroupKFold(groups=ID)` in every CV; scaler and feature selector inside pipelines;
test subjects frozen before any fitting. Acquisition confound remains partially unresolved
(single site, task-duration differences excluded as a feature, no external cohort).

## 6. Preprocessing

No imputation (no missing values). Raw channel values are amplitude-quantized with undocumented
physical units, so preprocessing emphasizes scale tolerance: log-variance, autocorrelation,
relative band powers, spectral entropy. `StandardScaler` and `SelectKBest(f_classif, k=60)` are
fit inside each fold / inside the final pipeline only.

## 7. Feature Engineering

380 subject-level features: per-channel statistical (log std, log MAD, skew, kurtosis, ZCR),
temporal (ACF lag 1/2/5, Hjorth mobility/complexity), spectral (Welch PSD relative delta/theta/
alpha/beta/gamma power, log total power, spectral entropy, peak frequency, centroid) plus 20
montage-wide averages. Three pre-specified sets: primary 38, compact 95, rich 380.
See `src/features/engineering.py`; verified to reproduce the subject table to 1e-15.

## 8. Feature Selection

`SelectKBest(f_classif, k=60)` inside the CV pipeline for the rich set. No label-dependent
selection outside folds. Permutation importance and SHAP were used only post hoc for explanation.

## 9. Baseline Models

Stratified dummy: balanced accuracy 0.548 (chance). Logistic regression: 0.77–0.83.
The final model improves ~0.19 absolute balanced accuracy over the dummy.

## 10. Model Benchmark

19 models × 3 feature sets, 5-fold grouped CV: see `model_comparison.md` and
`experiments/benchmark_results.csv`. Best benchmark: LogReg-L2/rich 0.833; best AUC:
LogReg-L1/compact 0.884.

## 11. Hyperparameter Optimization

RandomizedSearchCV (10 iterations) for 8 candidates with 3-fold inner grouped CV nested inside
5 outer folds. Final SVC parameters: C=31.43, gamma=0.004335. All searches logged in
`experiments/tuning_results.csv` and `experiments/experiment_log.csv`.

## 12. Cross-Validation

- Nested grouped CV (final candidate): balanced accuracy 0.762, ROC-AUC 0.860.
- 5×5 repeated grouped CV on 102 subjects: **balanced accuracy 0.778 ± 0.031, ROC-AUC 0.843 ± 0.013**.
- Validation (18 subjects, model fitted on 84 train): balanced accuracy 0.667, ROC-AUC 0.648.

## 13. Final Evaluation — untouched 19-subject test set

| Metric | Value | 95% bootstrap CI |
|---|---:|---|
| Accuracy | 0.737 | [0.526, 0.895] |
| **Balanced accuracy** | **0.739** | [0.518, 0.917] |
| ROC-AUC | 0.733 | [0.478, 0.936] |
| PR-AUC | 0.797 | — |
| Precision (ADHD) | 0.778 | [0.444, 1.000] |
| Recall / sensitivity | 0.700 | [0.375, 1.000] |
| Specificity | 0.778 | — |
| F1 | 0.737 | [0.429, 0.917] |
| MCC | 0.478 | — |
| Cohen's kappa | 0.475 | — |
| Log loss | 0.645 | — |
| Brier score | 0.215 | — |

Confusion matrix (rows true Control/ADHD, columns predicted Control/ADHD): TN=7, FP=2, FN=3, TP=7.
The wide confidence intervals reflect only 19 test subjects; ROC-AUC CI includes 0.5, so
discrimination on this small test set is not statistically conclusive.

Test predictions: `predictions/final_test_predictions.csv`.

## 14. Error Analysis

Five errors: three ADHD subjects predicted Control (v28p p=0.279, v206 p=0.061, v288 p=0.269)
and two Controls predicted ADHD (v44p p=0.799, v151 p=0.885). High-confidence errors (v206, v151)
are the most concerning. With no demographic/subgroup metadata, subgroup analysis is impossible.
See `reports/tables/test_error_cases.csv` and `figures/evaluation/`.

## 15. Explainability

Top permutation-importance features (validation set): `P3__zcr` (ΔBAcc 0.158),
`GLOBAL__log_std` (0.100), `GLOBAL__log_mad` (0.078), `Pz__acf5` (0.069), `Fz__log_mad` (0.064).
SHAP global and individual explanations were generated via KernelExplainer on the 60 selected
features. Interpretation: the model relies on signal variability, complexity and long-range
temporal dependence — consistent with the univariate effects — **not** on absolute channel means.
SHAP explains predictions, not causality; and these dynamics may partly reflect the task/recording
protocol. See `figures/explainability/` and `reports/tables/permutation_importance.csv`.

## 16. Computational Performance

- Training time (final fit, 102 subjects, 380→60 features): **0.017 s**
- Batch=1 inference: **0.09 ms** (feature pipeline); full raw-EEG inference dominated by
  aggregation of ~16k samples (~0.1–0.3 s)
- Peak traced memory during inference: ~20 KB (model only)
- Serialized raw-EEG pipeline: **47.6 KB**; CPU-only, 8 cores available

Very low computational requirements; suitable for CPU/edge as a research prototype.

## 17. Final Model

`SVC` (RBF, C=31.43, gamma=0.00434, Platt probability calibration) preceded by
`StandardScaler` → `SelectKBest(k=60)`, trained on 102 subjects. Selected on repeated grouped
CV + validation; test used once. Artifacts in `models/best_model/` and `models/exported/`.

## 18. Inference

```bash
python src/inference/predict.py --input data/interim/inference_sample_raw_eeg.csv
# mode --features for pre-aggregated subject-feature CSV
```
Tested on an unseen test subject (v110): predicted Control, P(ADHD)=0.189584 — exactly matching
the frozen test prediction. Invalid input is rejected gracefully. The loader requires
`ml_project/src` on `sys.path` (handled by the script) because the saved raw pipeline references
`features.engineering`.

## 19. Limitations

1. Single undocumented-amplitude site; no external validation cohort → generalization unproven.
2. 121 subjects; final test n=19 with CIs spanning chance for ROC-AUC.
3. Task-duration differences and possible acquisition confound cannot be fully excluded.
4. No demographics, severity, medication timing, or subgroup metadata.
5. Amplitude scale sensitivity: ±10% gain changed P(ADHD) from 0.19 to 0.26/0.13.
6. Paper's 95.54% row-level accuracy is not comparable to this subject-level result.
7. Research prototype only — not a clinical device.

## 20. Reproducibility

Seed 42; Python 3.13.14; library versions in `requirements.txt`; dataset SHA-256, split manifest
(`data/splits/split_manifest.json`), feature metadata, hyperparameters, experiment log
(`experiments/experiment_log.csv`), and all scripts under `src/` are saved. Re-run order:
`build_subject_table.py` → `split.py` → `eda.py` → `benchmark.py` → `tuning.py` →
`repeated_selection_cv.py` → `finalize.py` → explainability / figures → `predict.py`.

## 21. Future Improvements

Highest value: obtain external validation cohort; confirm amplitude units and preprocessing;
acquire demographics and acquisition metadata; pre-register a compact feature set; replicate with
nested CV on a larger cohort; only then consider clinical-translation study designs.

---

**Assessment verdict applied:** CONDITIONALLY READY. Its conditions were met before training, and
its restrictions (no row-level model, no random split, no clinical claim, external validation
required) were respected throughout. Remaining limitations are reported rather than minimized.
