# Recommendations & Remediation Plan

## Must fix before ML

| # | Problem | Severity | Evidence | Action | Requires new data? |
|---:|---|---|---|---|---|
| 1 | Target defined at subject level but stored per row | Critical | Class constant within each ID; lag-1 autocorr 0.62–0.97 | Re-frame to one observation per subject: aggregate each subject's 19 channels into temporal/spectral features | No |
| 2 | No metadata / data dictionary | Critical | No documentation supplied; units/band/rate unknown | Obtain the source paper, dataset page, and protocol; record units, band, sampling rate, reference, preprocessing | No (but needs external source) |
| 3 | Subject leakage | Critical | 121 subjects, thousands of rows each | Use StratifiedGroupKFold on `ID`; never a random row split | No |
| 4 | ID / row-order encode class | High | ID ranges align with class; file sorted ADHD then Control | Drop `ID` and row index from features; use `ID` only as group key | No |
| 5 | Acquisition confound unexcludable | High | std d≈−0.51, lag-1 d≈+0.54 on nearly all channels | Compare against site/device/protocol metadata; run sensitivity analyses; seek external cohort | Yes |
| 6 | Overfitting risk from small N | High | 121 subjects, ~6.4 per raw feature | Prefer a small, pre-specified feature set; nested group-CV; regularized models | No |

## Strongly recommended

| # | Problem | Action | Requires new data? |
|---:|---|---|---|
| 7 | Extreme outliers | Verify scale with documentation; winsorize or robust-scale using fold-local statistics | No |
| 8 | Unequal rows per subject | Weight each subject equally (one aggregated row per subject) | No |
| 9 | No external validation | Acquire an independent ADHD/control EEG cohort with documented acquisition | Yes |
| 10 | No demographics | Obtain age, sex, medication, severity, comorbidity, site, device | Yes |
| 11 | No timestamps | Obtain recording dates/times to enable temporal checks | Yes |

## Optional improvement

| # | Action |
|---:|---|
| 12 | Regularization or PCA fit inside CV folds to reduce variance |
| 13 | Scientifically justified signal augmentation (see below) |
| 14 | Sensitivity analysis excluding extreme-value rows |

---

## Recommended ML tasks (ranked)

### 1. Best option — Subject-level binary classification (ADHD vs Control)

- **Target:** `Class` at the subject level (121 observations)
- **Features:** per-subject aggregates — temporal (lag-1 autocorrelation, variability, skew) and
  spectral (band power ratios, entropy) features per channel
- **Preprocessing:** verify units; robust scaling; fold-local transforms; equal subject weighting
- **Expected difficulty:** Difficult — small N, unresolved confound
- **Validation:** nested StratifiedGroupKFold on `ID`
- **Leakage risks:** subject, acquisition, metadata (all described above)
- **Model families:** regularized logistic regression, linear SVM, small gradient-boosted trees,
  random forest, shallow regularized MLP

### 2. Strong alternative — Signal-processing / feature-engineering research

Use the 2.16M-row time series to study EEG dynamics and derive robust subject-level features.
This is a legitimate research contribution that does not require claiming a clinical classifier.
Validation remains subject-level.

### 3. Experimental — Unsupervised subject-level structure analysis

Clustering or dimensionality reduction on 121 aggregated subject vectors. Useful for
hypothesis generation, but likely dominated by the acquisition confound; results should be
treated as descriptive only.

## Not recommended

- Row-level classification (invalid target semantics + subject leakage)
- Deep end-to-end models on 121 subjects (severe overfitting)
- Any clinical / deployment claim from this dataset alone

## Recommended validation strategy

- **Primary:** `StratifiedGroupKFold` with `groups=ID`, `y=Class`, 5 folds, repeated with
  different seeds for stability estimates.
- **Nested tuning:** inner grouped CV within each training fold.
- **Holdout:** if a single split is needed, 70% / 15% / 15% by **subject**, stratified by class.
- **All transforms** (scaling, selection, PCA, aggregation) fit on training folds only.
- **External validation:** required for any generalization claim.
- **Why:** the independent unit is the subject; conventional random row splitting is invalid.

## Data augmentation assessment

- **Signal/time-series augmentation** (jitter, scaling, time masking, frequency perturbation)
  could be justified for training a 1D CNN on raw windows, but must be applied **within folds**,
  must preserve physiological plausibility, and cannot create new subjects.
- **SMOTE-like oversampling of rows is not appropriate**: the minority class is already balanced
  at the subject level, and synthetic rows from the same subject would intensify leakage.
- Augmentation cannot fix the small number of independent subjects or the missing metadata.

## Synthetic data assessment

Synthetic data would **not** solve the core problems here. The bottlenecks are (a) 121 real
subjects, (b) unknown measurement semantics, and (c) unexcludable acquisition confounding.
Synthetic samples cannot supply real-world demographic, site, or device diversity and may
manufacture spurious confidence. Privacy is not the limiting factor either — the data are
already de-identified by opaque IDs. Use only for sensitivity analyses after real-data
validation, never as a replacement for an external cohort.

## External dataset requirements (priority order)

1. Documentation / source paper / data dictionary for the existing data (highest value, no new subjects needed)
2. Independent external ADHD/control EEG cohort with documented acquisition and same montage
3. Demographics, site, device, medication, severity, and diagnostic criteria for existing subjects
4. Timestamps / collection period
5. Artifact-labeled or resting-state/task-condition annotations

## Computational feasibility

| Representation | Size | Requirement |
|---|---|---|
| Full CSV | 267 MB on disk; ~165 MB in memory as float32 | Low–Moderate |
| Per-subject aggregated table | 121 rows × ~50 features | Very Low |
| Per-channel time-series feature extraction | 19 × 2.16M values | Low–Moderate on CPU |

CPU-only hardware is sufficient. The recommended subject-level approach is lightweight and
well suited to standard laptops or edge devices once trained; deep raw-signal models are
unnecessary and likely counterproductive.

## Research potential

- **Student projects / exploratory analysis:** Good — with strict subject-level grouping.
- **Academic research:** Moderate — contingent on documentation and confound analysis.
- **Publication:** Low without external validation and protocol documentation.
- **Benchmarking:** Low — no standard split, no documented task definition.
- **Edge AI:** Possible only as a deployment demonstration after a validated model exists.
- **Clinical research / deployment:** Not supported by this dataset alone.

## Final recommendation

Do not train a row-level classifier and do not report random-split accuracy. Obtain the dataset
documentation, re-frame the problem at the subject level, enforce grouped subject-level
validation, exclude `ID` and row order, and treat any observed variance/autocorrelation effect
as potentially acquisition-driven until external evidence says otherwise. Proceed only as a
scientifically scoped exploratory study, not as a clinical ML project.
