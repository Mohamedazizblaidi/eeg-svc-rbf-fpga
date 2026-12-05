# Data Leakage Risk Assessment

## Overall leakage risk: **CRITICAL**

This rating is driven by the structure of the data, not by any single suspicious column. The
dataset can produce excellent-looking results under the wrong evaluation protocol for reasons
entirely unrelated to ADHD.

---

## 1. Subject leakage — **CRITICAL**

- 2,166,383 rows come from only **121 subjects**, 7,983–43,252 rows each.
- Rows within a subject are consecutive time points with lag-1 autocorrelation 0.62–0.97.
- `Class` is constant within a subject.
- Therefore a plain random row split puts near-identical neighboring samples from the same
  subject in both train and test, and the test label is fully determined by the subject.

**Consequence:** random-split accuracy is not a valid estimate of generalization to a new
person. Any such result should be assumed to be leakage-driven until proven otherwise.

**Required control:** group by `ID` in every split (StratifiedGroupKFold / GroupShuffleSplit).

## 2. Metadata leakage — **HIGH**

- `ID` is an identifier and must never be a feature.
- Its numeric part is strongly associated with class (e.g., IDs 1–25 all ADHD; 51–150 nearly
  all Control; 301+ all Control). Including it, or any feature derived from it (e.g., a numeric
  encoding, or row position in the sorted file), would create severe leakage.
- The file is sorted by class then subject, so **row index / row order also encodes the label**
  (first block ADHD, second block Control). Row index must not be used as a feature.

## 3. Temporal leakage — **HIGH (if row-level prediction is attempted)**

- Rows are ordered in time within each subject block.
- No timestamps are supplied, so a chronological split cannot be constructed.
- For any sequence model, using future samples to predict earlier ones would be leakage.
- The correct framing (subject-level classification from aggregated features) largely avoids
  this, but only if aggregation is done per subject without cross-subject mixing.

## 4. Acquisition / confound leakage — **HIGH**

At the subject level, class differences are systematic across nearly all channels:

| Feature statistic | ADHD mean | Control mean | Cohen's d (median across 19 channels) |
|---|---:|---:|---:|
| Mean amplitude | ≈ identical | ≈ identical | 0.048 (mean absolute) |
| Standard deviation | 182.3 | 230.5 | −0.51 |
| Lag-1 autocorrelation | 0.778 | 0.605 | +0.54 |

Every channel shows lower variance and higher autocorrelation in ADHD subjects (lag-1 d ranges
0.24–0.98; std d ranges −0.17 to −0.97). This could reflect genuine physiology, **or** differing
recording/filtering/artifact conditions between the two groups. With no site, device, or
protocol metadata, acquisition leakage **cannot be excluded**. This is not resolvable by any
splitting strategy and requires external evidence.

## 5. Preprocessing leakage — **MODERATE (risk at implementation time)**

Any scaling, normalization, feature selection, PCA, or aggregation must fit only on training
folds. Because subject-level features are derived from millions of rows, it is tempting to
compute global statistics first — that would leak validation/test subjects into preprocessing.
Nested group-CV with fold-local transforms is required.

## 6. Target leakage — **LOW**

No feature directly encodes `Class`. The label is not computable from the 19 channel values
by any obvious deterministic rule; row-level mean differences are ≈ 0.001 SD.

## 7. Duplicate / near-duplicate leakage — **MODERATE**

- Exact duplicates are negligible (45 rows, 0.002%).
- **Near-duplicates are pervasive**: temporal adjacency between consecutive rows creates
  highly similar samples that will straddle any random split. This is the same mechanism as
  subject leakage and is equally critical.

## 8. Label-construction / post-outcome leakage — **LOW / UNKNOWN**

No post-outcome variables are present and no evidence that labels were derived from features.
Provenance is undocumented, so this cannot be fully ruled out.

---

## Leakage summary

| Leakage type | Risk |
|---|---|
| Subject | **CRITICAL** |
| Metadata (ID / row order) | **HIGH** |
| Temporal | **HIGH** |
| Acquisition / confound | **HIGH** |
| Preprocessing | **MODERATE** |
| Near-duplicate | **MODERATE** (same mechanism as subject) |
| Exact duplicate | Low |
| Target | Low |
| Label construction / post-outcome | Low / Unknown |

**Bottom line:** the dataset is only safe for ML if the unit of analysis is the **subject**,
`ID` and row order are excluded, all splits are grouped by subject, and preprocessing is
fold-local. Even then, acquisition confounding remains an open scientific question.
