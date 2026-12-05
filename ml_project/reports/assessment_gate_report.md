# Mandatory Pre-Flight Gate Report

**Date:** 2026-11-22
**Status:** WORK STOPPED — prerequisites for ML not satisfied with available data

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
| 2 | Obtain source paper / dataset page / protocol; record units, band, sampling rate, reference, preprocessing | **NO** | No documentation file and no dataset link supplied (only `<DATASET_LINK>` placeholder); external lookup forbidden by folder scope |
| 3 | Use `StratifiedGroupKFold` on `ID`; never random row split | YES | Local data sufficient |
| 4 | Drop `ID` and row index from features; use `ID` only as group key | YES | Local data sufficient |
| 5 | Compare against site/device/protocol metadata; sensitivity analyses; seek external cohort | **NO (partial)** | Sensitivity analyses feasible locally; site/device/protocol metadata and external cohort are explicitly marked "Requires new data: Yes" in the assessment |
| 6 | Small pre-specified feature set, nested group-CV, regularized models | YES | Local data sufficient |

## 6. Gate decision

The governing instruction is: *"If the verdict is CONDITIONALLY READY, complete every 'must fix
before ML' action first. If any required action cannot be completed with the available data,
stop and report it instead of proceeding."*

Actions **2** and **5** cannot be completed with the available data. Therefore:

**STOP. No model has been trained. No split, preprocessing, or feature-engineering step has
been executed. The test set remains untouched. No metric is reported.**

This is not a contradiction of the assessment — it is the direct application of its own final
recommendation: "Proceed only ... after the Critical blockers are addressed."

## 7. What is required to unblock

1. **Highest priority — dataset documentation:** provide the dataset link (URL) or the source
   paper / data dictionary specifying units, frequency band, sampling rate, electrode reference,
   and preprocessing. This resolves Critical blocker #2.
2. **Acquisition metadata:** site/device/protocol information for the 121 subjects, to test
   whether the large variance/autocorrelation class differences are physiological or artifacts.
   Resolves High blocker #5 (partially; sensitivity analyses can be run locally now).
3. **Optional but valuable:** external ADHD/control EEG validation cohort and demographics.

## 8. Options for the user

- **A.** Supply the documentation link/file → I resume and execute the full ML workflow under
  subject-level grouped validation.
- **B.** Explicitly waive the documentation requirement and authorize a strictly exploratory,
  subject-level study that reports unknown units and unresolved acquisition confounding as
  standing limitations (no clinical claims). I would then execute the full workflow.
- **C.** Switch to a non-ML data-science task (EDA / visualization / insight extraction) on the
  dataset, which does not require the ML prerequisites.

Awaiting decision. No ML workflow will resume without an explicit new instruction.
