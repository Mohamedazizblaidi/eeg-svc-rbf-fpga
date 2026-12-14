# Dataset Profile — `adhdata.csv`

## 1. Identification

| Item | Finding | Basis |
|---|---|---|
| Dataset name | EEG data for ADHD / Control children | Source DOI cited in project README |
| Version | Unknown | No version information present |
| Source / origin | IEEE DataPort, DOI `10.21227/rzfh-zn36` | Project citation and source metadata |
| Format | Single comma-separated CSV | Observed |
| File size | 267,279,775 bytes (~255 MiB) | Observed |
| Number of files | 1 | Observed |
| Records | 2,166,383 | Observed |
| Columns | 21 | Observed |
| Labels | `Class` ∈ {ADHD, Control} | Observed |
| Grouping key | `ID` (121 unique values, all prefixed `v`) | Observed |
| Metadata files | Aggregate project metadata only | Observed |
| Documentation / README | Source citation and project documentation | Observed |

The source DOI and high-level cohort description are now documented. Findings about the CSV's
structure below are **directly observed**; inferences are explicitly marked. The signal units,
frequency band, electrode reference and complete preprocessing remain unverified.

## 2. Schema

| Column | Type (as loaded) | Role | Unique values |
|---|---|---|---|
| Fp1, Fp2, F3, F4, C3, C4, P3, P4, O1, O2, F7, F8, T7, T8, P7, P8, Fz, Cz, Pz | float32 (all values integer-valued) | 19 EEG electrode features | 228–246 each |
| Class | string | Target label | 2 |
| ID | string | Subject identifier / group key | 121 |

The 19 column names are standard 10–20 EEG electrode positions (frontal, central, parietal,
occipital, temporal, and midline sites). **Inference:** these are EEG channels. The underlying
quantity (raw amplitude, filtered amplitude, band power, or other transform) is **unknown**.

## 3. Dimensionality

- Rows: 2,166,383
- Raw features: 19
- Samples/features ratio: 113,989:1 (misleading — see independence)
- **Independent subjects: 121**
- Subjects/feature ratio: ~6.4:1 (the ratio that actually matters for a subject-level classifier)
- Rows per subject: min 7,983, median 16,697, max 43,252 (mean 17,904, SD 6,207)

## 4. Class distribution

### Row level
| Class | Rows | Percent |
|---|---:|---:|
| ADHD | 1,207,069 | 55.718% |
| Control | 959,314 | 44.282% |

### Subject level (independent units)
| Class | Subjects | Percent |
|---|---:|---:|
| ADHD | 61 | 50.4% |
| Control | 60 | 49.6% |

The row-level imbalance is driven by unequal recording lengths: ADHD subjects contribute a
median of 18,389 rows (max 43,252) versus 15,629 for Controls (max 25,985). Row-level class
prevalence is therefore **not** a population prevalence estimate.

## 5. Value characteristics (all 19 channels)

All 19 channels share a striking profile:

- 100% of values are integer-valued despite being stored as floats.
- Only 228–246 unique values per channel across 2.16M rows.
- Median values cluster tightly at ~121 or ~126; means ~135–142.
- Grid structure: ~89% of adjacent sorted levels differ by ~35 units (step ≈ 35.7),
  with a few very large gaps (e.g., 4,204 → 4,802 → 13,813 in Fp1).
- Substantial negative values (roughly 13–22% of rows per channel).
- Extreme kurtosis (17.8–47.7) and heavy tails.
- 99th percentiles mostly in the range ~420–965; absolute maxima up to 13,813.

**Inference:** the data were quantized/scaled from a continuous source onto an integer grid.
The physical unit and scaling factor are **unknown**.

## 6. Correlation structure

Pairwise Pearson correlations (200k-row sample, `tables/feature_correlation.csv`) follow
scalp topology: homologous left/right pairs are strongly correlated (Fp1–Fp2 r≈0.64, F3–F4
r≈0.51, C3–C4 r≈0.40, P3–P4 r≈0.41, O1–O2 r≈0.32, T7–T8 r≈0.33), as are adjacent
frontocentral sites (F3–C3 r≈0.80, C3–P3 r≈0.79, P4–O2 r≈0.76). This is physiologically
plausible for volume-conducted EEG and argues against fully random data.

## 7. Structure and ordering

- The file is **sorted by class then by subject**: 1 contiguous ADHD block followed by 1
  contiguous Control block; within each class, subjects appear as contiguous blocks.
- 121 contiguous subject blocks (120 ID transitions).
- Within each subject block, rows are sequential time points with high lag-1 autocorrelation
  (0.62–0.97 across the first 10 subjects; mean across subjects 0.78 ADHD vs 0.61 Control).

## 8. Target semantics

`Class` is a **subject-level** attribute replicated across every time point of a subject.
No row-level event, epoch, or outcome is present. Consequently the true prediction unit is
the subject, not the row.

## 9. Intended use

The cited source describes an ADHD / Control children's EEG dataset collected during a visual
attention task. This assessment is limited to the local file; it does not establish clinical
validity or fitness for diagnosis.

## 10. Observed vs stated vs inferred vs unknown

| Category | Content |
|---|---|
| **Observed** | File size, schema, row/column counts, class counts, subject counts, missingness, duplicates, value distributions, correlations, ordering, autocorrelation |
| **Stated in documentation/link** | Dataset title, cohort age range, channel count, sampling rate, visual-attention task, and CC BY 4.0 source license are cited in project documentation |
| **Reasonable inference** | Columns are EEG electrodes; values are quantized/scaled samples; rows are time series; label is a clinical group membership |
| **Unknown** | Signal units, frequency band, complete preprocessing, collection site/device/period, demographics, detailed diagnostic criteria, ground-truth provenance, participant consent/ethics status |
