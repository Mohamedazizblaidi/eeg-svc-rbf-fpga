# Readiness Assessment & Scorecard

## Scorecard

Scores are evidence-based judgments, not measurements. The mean is reported only for
transparency and **does not determine the final status**.

| Dimension | Score /10 | Risk | Evidence |
|---|---:|---|---|
| Data quality | 8 | Low | 0 missing, 45 exact dupes (0.002%), coherent topology; quantized grid and unverified outliers |
| Sample size (rows) | 9 | Low | 2,166,383 rows |
| Sample size (independent subjects) | 4 | High | 121 subjects; ~6.4 subjects per raw feature |
| Label quality | 6 | Medium | Internally consistent per subject; provenance/criteria undocumented |
| Feature quality | 3 | High | 19 quantized integer channels; units/band/rate/preprocessing unknown |
| Independence | 2 | Critical | lag-1 autocorrelation 0.62–0.97; rows are time points |
| Leakage risk | 2 | Critical | subject leakage, ID-class coupling, acquisition confound |
| Class balance | 8 | Low | 61/60 subjects; 55.7/44.3 rows (length artifact) |
| Representativeness | 2 | Critical | no demographics, site, device, or period |
| Metadata | 1 | Critical | no data dictionary or documentation of any kind |
| Evaluation feasibility | 4 | High | grouped CV possible; 121 groups; no external cohort |
| Generalization potential | 3 | High | single undocumented source; confound unexcluded |

**Diagnostic mean: 4.33 / 10.**

## Critical blockers

| Rank | Blocker | Severity |
|---:|---|---|
| 1 | Subject-level label broadcast over autocorrelated time-point rows; invalid target semantics for row-level learning | Critical |
| 2 | No metadata / data dictionary (units, band, sampling rate, protocol, demographics all unknown) | Critical |
| 3 | Subject leakage under any random row split | Critical |
| 4 | ID number encodes class cohort; row order encodes class | High |
| 5 | Acquisition confound cannot be excluded (uniform variance/autocorrelation differences) | High |
| 6 | Only 121 independent subjects with no external validation cohort | High |
| 7 | Extreme outliers and unverified quantization | Medium |
| 8 | Unequal rows per subject causing row-level weighting bias | Medium |

A dataset with a higher average score but a critical leakage or ground-truth problem would
still not be ready; here three critical blockers independently prevent an READY classification.

## Why not NOT READY?

The file is structurally clean, labels are internally consistent, subjects are near-balanced,
there is measurable subject-level signal (lag-1 autocorrelation d≈0.54, std d≈0.51), and
grouped subject-level evaluation is feasible. A scientifically valid, carefully scoped research
study is possible once documentation is obtained and the unit of analysis is corrected. That
meets the definition of CONDITIONALLY READY, not NOT READY.

## Why not READY?

Three independent Critical blockers remain: the target is not defined at the row level, no
metadata exists to interpret the measurements, and the default evaluation protocol leaks
subjects. No high-impact ML result can be trusted until these are addressed.

## Why not INSUFFICIENT INFORMATION?

Enough was directly observed to evaluate structure, labels, independence, leakage, and task
feasibility. Missing information affects *interpretation and generalization*, not the ability
to classify readiness conditionally.

## Final classification

**CONDITIONALLY READY** — for exploratory, subject-level academic research only, subject to
the mandatory remediation in `recommendations.md`.

**Explicitly NOT READY** for row-level classification, random-split evaluation, clinical
interpretation, or deployment.
