# Historical Pre-Training Gate Report

**Date:** 2026-11-22
**Status:** HISTORICAL CHECKPOINT — superseded by the completed model evaluation in
[`final_report.md`](final_report.md)

## 1. Inputs read

- `machine-learning-project.md` (mandatory ML engineering skill) — read in full (2071 lines).
- `dataset_assessment/` — complete directory read: all 7 Markdown reports, all 17 CSV tables,
  all JSON profiles, and all figure files listed. Treated as read-only authoritative input.

## 2. Dataset identity confirmation

The assessment describes the dataset in this folder:

| Check | Assessment | Observed now | Match |
|---|---|---|---|
| File name | `adhdata.csv` | `adhdata.csv` | YES |
| File size | 267,279,775 bytes | 267,279,775 bytes | YES |
| Data rows | 2,166,383 | 2,166,383 (2,166,384 lines incl. header) | YES |
| Subjects | 121 (61 ADHD / 60 Control) | 121 | YES |
| Columns | 21 | 21 | YES |

SHA-256 of local file: `C9A7262CEFC70688247DB248A2DEFEE3C63AB3E3C2AD0E3189C394CAF2281D73`
(the assessment did not record a hash; identity is established by name, size, and row count).

## 3. Assessment verdict

**CONDITIONALLY READY** — exploratory/academic subject-level research only.
Explicitly NOT READY for row-level learning, random-split evaluation, clinical interpretation,
or deployment. Diagnostic scorecard mean 4.33/10, with three Critical blockers.

## 4. Required findings extracted and adopted

- **Supported task:** subject-level binary classification (ADHD vs Control) from 121 subjects
  using aggregated temporal/spectral features. Unsupported: row-level classification,
  regression, forecasting, clinical/deployment use.
- **Critical blockers:** (1) subject-level label broadcast over autocorrelated time-point rows;
  (2) no metadata / data dictionary; (3) subject leakage under random row split.
- **High blockers:** ID encodes cohort; acquisition confound unexcludable; only 121 subjects,
  no external validation.
- **Validation:** `StratifiedGroupKFold` with `groups=ID`, nested tuning, never a random row
  split; 70/15/15 subject-level split if a single holdout is used; all transforms fold-local.
- **Models:** regularized logistic regression, linear SVM, small boosted trees, random forest;
  no deep end-to-end models on 121 subjects.
- **Computational difficulty:** Low–Moderate (full file ~165 MB float32); Very Low for the
  121-row subject table. CPU sufficient.
- **Scientific potential:** moderate exploratory academic value; low publication potential
  without documentation and external validation; none for clinical deployment.

## 5. "Must fix before ML" feasibility check

| # | Required action | Can complete with available data? | Reason |
|---:|---|---|---|
| 1 | Re-frame to one row per subject with aggregated temporal/spectral features | YES | Local data sufficient |
| 2 | Obtain source paper / dataset page / protocol; record units, band, sampling rate, reference, preprocessing | **PARTIAL** | A source DOI and high-level protocol details were documented later; signal units, frequency band, reference, and full preprocessing remain unverified |
| 3 | Use `StratifiedGroupKFold` on `ID`; never random row split | YES | Local data sufficient |
| 4 | Drop `ID` and row index from features; use `ID` only as group key | YES | Local data sufficient |
| 5 | Compare against site/device/protocol metadata; sensitivity analyses; seek external cohort | **NO (partial)** | Sensitivity analyses feasible locally; site/device/protocol metadata and external cohort are explicitly marked "Requires new data: Yes" in the assessment |
| 6 | Small pre-specified feature set, nested group-CV, regularized models | YES | Local data sufficient |

## 6. Gate decision

At the time of this checkpoint, the governing instruction was: *"If the verdict is CONDITIONALLY
READY, complete every 'must fix before ML' action first. If any required action cannot be
completed with the available data, stop and report it instead of proceeding."*

Actions **2** and **5** cannot be completed with the available data. Therefore:

**At this checkpoint, no model had been trained and no metrics were available.** A subsequent
authorized workflow trained and evaluated a model; its results are documented in
[`final_report.md`](final_report.md). This later work did not resolve the missing signal
documentation or lack of an external validation cohort; those remain limitations.

This gate report is retained as a historical record, not as the current project status.

## 7. What is required to unblock

1. **Highest priority — dataset documentation:** provide the dataset link (URL) or the source
   paper / data dictionary specifying units, frequency band, sampling rate, electrode reference,
   and preprocessing. This resolves Critical blocker #2.
2. **Acquisition metadata:** site/device/protocol information for the 121 subjects, to test
   whether the large variance/autocorrelation class differences are physiological or artifacts.
   Resolves High blocker #5 (partially; sensitivity analyses can be run locally now).
3. **Optional but valuable:** external ADHD/control EEG validation cohort and demographics.

## 8. Current status

The model has since been trained and evaluated using subject-level grouped validation. See
[`final_report.md`](final_report.md) for aggregate results and [`README.md`](../../README.md)
for the remaining scientific and release limitations.
