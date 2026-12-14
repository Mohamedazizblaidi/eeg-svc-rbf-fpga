# Dataset ML Readiness Assessment — EEG ADHD (`adhdata.csv`)

> **Scope note.** This assessment profiles the local `Dataset/adhdata.csv` file. The repository
> now cites the source DOI `10.21227/rzfh-zn36`; its publication metadata describes the cohort
> and high-level collection protocol and lists CC BY 4.0. The profiling pass itself was based on
> the local file. Signal units, frequency band, electrode reference and complete preprocessing
> remain unverified. A data license does not establish participant consent or ethics approval.
> The original dataset was not modified.

---

## Is this dataset valid?

**Data-quality validity: acceptable-to-good at the file level; questionable at the measurement level.**
The CSV is structurally clean: 2,166,383 rows × 21 columns, zero missing values, consistent
per-subject labels, only 45 exact duplicate rows (0.002%), and physiologically plausible
topographic correlation between homologous electrode sites. However, the values are quantized
onto a coarse integer grid (~230 levels per channel, ~89% of grid steps ≈ 35 units), contain
extreme outliers (max 13,813 vs 99th percentile ≈ 965), and the **meaning of the 19 numeric
columns is undocumented** — units, frequency band, sampling rate, reference, and preprocessing
are all unknown. Validity of the *measurements* cannot be established from the file alone.

## Is this dataset suitable for machine learning?

**Yes, with conditions** — but *only* for carefully scoped, subject-level, grouped-validation
research. It is **not** suitable for naive row-level classification, and **not** for clinical
deployment or clinical claims.

## Overall status

**CONDITIONALLY READY** (for exploratory/academic subject-level research only)
**NOT READY** for row-level supervised learning, clinical interpretation, or deployment.

The diagnostic mean of the 12-dimension scorecard is 4.33/10, but the average is explicitly
not the decision driver: three Critical blockers (independence/leakage, missing metadata,
target semantics) independently prevent an READY classification.

---

## What ML tasks are supported?

| Task | Supported? | Notes |
|---|---|---|
| Subject-level binary classification (ADHD vs Control) | **Yes — best option** | 121 independent subjects; aggregate each subject to temporal/spectral features; grouped CV. |
| Unsupervised subject clustering / representation learning | Conditional | 121 subjects; may be dominated by acquisition confound; low reproducibility. |
| Anomaly / artifact detection on the time series | Conditional | Time series structure exists, but no artifact labels and unknown units. |
| Signal-processing / feature-engineering research | Yes | Raw time series available for spectral/temporal feature extraction. |
| Row-level binary classification | **No (scientifically invalid)** | Label is subject-level; rows are autocorrelated time points; random split leaks subjects. |
| Regression | **No** | No continuous target exists. |
| Multiclass / multilabel / ranking / forecasting | **No** | No such targets; no timestamps or horizons. |
| Clinical decision support / deployment | **No** | No clinical metadata, external validation, or ground-truth documentation. |

## What tasks are NOT supported, and why

- **Row-level classification:** 2.16M rows are not 2.16M independent examples. They are ~8k–43k
  consecutive time points per subject (lag-1 autocorrelation 0.6–0.97). The label is constant
  within a subject. Random row splitting places the same subject in train and test.
- **Any clinical task:** no age, sex, diagnosis criteria, severity, medication, site, device,
  or outcome metadata; no external cohort; no evidence of clinical ground truth quality.
- **Regression / forecasting:** no continuous target and no timestamps.

## Main risks (priority order)

1. **Subject leakage** from row-level splits (Critical) — would produce dramatically inflated results.
2. **No metadata / data dictionary** (Critical) — features cannot be interpreted or validated.
3. **Target semantics** (Critical) — subject-level diagnosis repeated across time points.
4. **ID encodes cohort** (High) — ID numbers 1–25 all ADHD, 51–150 nearly all Control, 301+ all Control.
5. **Acquisition confound unexcludable** (High) — uniform variance/autocorrelation differences across all channels.
6. **Small independent sample** (High) — 121 subjects, ~6.4 subjects per raw feature.
7. **Extreme outliers / quantization** (Medium) — scale artifacts possible.
8. **Unequal rows per subject** (Medium) — row-level weighting biases toward certain ADHD subjects.

## What must be fixed

See `recommendations.md` and `tables/remediation_plan.csv`. In short: obtain documentation;
re-frame to one-row-per-subject aggregated features; enforce `StratifiedGroupKFold` on `ID`;
drop `ID` from features; investigate the acquisition confound; handle outliers; obtain an
external cohort and demographics.

## What additional data is needed

Highest value: **(1)** dataset documentation/protocol/data dictionary; **(2)** an independent
external ADHD/control EEG cohort with documented acquisition; **(3)** demographics, site,
device, medication, and severity metadata for the existing 121 subjects.

## What validation strategy should be used

`StratifiedGroupKFold` (or repeated `GroupShuffleSplit` with stratification) using **`ID` as
the grouping variable** and `Class` as the stratification label, at the **subject** level.
All feature engineering, scaling, and selection must be fit inside each training fold.
Recommended split: 70% train / 15% validation / 15% test by subject, with an external
holdout cohort if obtainable. Never use a plain random row split.

## What model families are potentially appropriate

For subject-level aggregated features: regularized logistic regression (L1/elastic net),
linear SVM, small gradient-boosted trees, random forest, and — only with strong regularization —
shallow MLPs. Avoid deep end-to-end models on only 121 subjects. For the raw time series:
feature-based classical ML is preferred; 1D CNNs are experimental and require augmentation
that must be scientifically justified and applied only within folds.

## Expected difficulty

**Difficult.** Row-level apparent separability is near zero (class-mean differences ≈ 0.001 SD),
subject-level mean effects are negligible (mean |d| ≈ 0.048), but subject-level *temporal*
effects are moderate-to-large (lag-1 |d| median 0.54, std |d| median 0.51). The real task is
therefore small-N (121) feature engineering under an unresolved acquisition confound, with no
external validation.

---

# Final Executive Summary

```text
DATASET ML READINESS ASSESSMENT

Dataset:                 EEG ADHD — local file Dataset/adhdata.csv (single CSV, 267,279,775 bytes)
Task Candidate:          Subject-level binary classification (ADHD vs Control) from 19-channel EEG

Overall Status:          CONDITIONALLY READY (research only)
                         NOT READY for row-level learning or clinical use

Overall Quality:         Acceptable (file); Poor (metadata/documentation)

Sample Count:            2,166,383 rows
Independent Subject Count: 121 (61 ADHD / 60 Control)

Feature Count:           19 numeric EEG channels + Class (label) + ID (group/identifier)
Target:                  Class = {ADHD, Control}, subject-level diagnosis repeated per row

Label Quality:           Partially reliable — internally consistent per subject; diagnosis
                         source/criteria/rater/confidence undocumented
Sample Size Adequacy:    Rows: abundant. Independent subjects: small (121; ~6.4/feature)
Data Quality:            Good structurally; quantized grid, 45 exact duplicate rows,
                         18 rows with |value|>5000, unknown units
Leakage Risk:            CRITICAL — subject leakage on random row splits; ID encodes cohort;
                         acquisition confound unmeasured
Class Balance:           Good at subject level (61/60); 55.7%/44.3% at row level
Representativeness:      Unknown / poor — no demographics, site, device, or period metadata
Metadata Quality:        Critical — none supplied
Evaluation Feasibility:  Conditional — grouped subject-level CV possible; no external cohort
Generalization Potential: Low — single undocumented source

Critical Blockers:
  1. Critical — Subject-level label on autocorrelated row data (invalid target semantics)
  2. Critical — No metadata / data dictionary (units, band, rate, protocol unknown)
  3. Critical — Subject leakage under random row split
  4. High     — ID number encodes class cohort
  5. High     — Acquisition confound cannot be excluded
  6. High     — Only 121 independent subjects; no external validation

Required Actions:
  - Obtain dataset documentation / data dictionary / collection protocol
  - Re-frame to one row per subject with engineered temporal + spectral features
  - Use StratifiedGroupKFold on ID; never a random row split
  - Drop ID from the feature set; use it only as the group key
  - Test and document whether variance/autocorrelation effects are physiological or acquisition-driven
  - Winsorize/robust-scale verified outliers; weight subjects equally
  - Acquire an external cohort and subject demographics

Recommended ML Tasks:
  1. Subject-level ADHD vs Control classification (aggregated temporal/spectral features)
  2. Signal-processing / feature-engineering research on the raw 19-channel time series
  3. Exploratory unsupervised structure analysis at the subject level (experimental)

Recommended Validation Strategy:
  StratifiedGroupKFold on ID (subject-level), nested for hyperparameter tuning;
  70/15/15 subject-level train/validation/test; external cohort if obtainable.

Recommended Model Families:
  Regularized logistic regression, linear SVM, small gradient-boosted trees,
  random forest; shallow MLP only with strong regularization. 1D CNN experimental.

Additional Data Required:
  Dataset documentation/protocol; external ADHD/control EEG cohort; age, sex, site,
  device, medication, severity, and diagnostic-criteria metadata.

Computational Difficulty: Low–Moderate for the full file on CPU (2.16M × 19 float32 ≈ 165 MB);
                          Very Low for subject-level aggregated table (121 rows).

Scientific Potential:    Moderate for exploratory academic research; low for publication
                         without documentation and external validation; none for clinical
                         deployment from this dataset alone.

Main Limitations:        No metadata; subject-level label on time-point rows; 121 subjects;
                         ID-class confounding; unexcludable acquisition confound; outliers.

Final Recommendation:    Do NOT train a row-level classifier and do NOT report random-split
                         accuracy. Proceed only with a subject-level, group-cross-validated,
                         documented study after the Critical blockers are addressed. Treat
                         any high accuracy from random row splits as leakage, not insight.
```

---

## Artifact index

| File | Contents |
|---|---|
| `dataset_profile.md` | Full structural/statistical profile, identification, intended use |
| `data_quality_report.md` | Duplicates, outliers, quantization, consistency, quality rating |
| `label_quality_report.md` | Target audit, subject consistency, ID-class confounding |
| `leakage_risk_report.md` | All leakage types assessed, risk level |
| `representativeness_report.md` | Population, site, device, temporal, distribution shift |
| `readiness_assessment.md` | Scorecard, blockers, status rationale |
| `recommendations.md` | Remediation plan, ML tasks, validation, augmentation, external data |
| `tables/` | Machine-readable evidence tables |
| `figures/` | 13 assessment figures |
| `profile_*.py`, `make_*.py` | Reproducible analysis scripts (no model training) |
