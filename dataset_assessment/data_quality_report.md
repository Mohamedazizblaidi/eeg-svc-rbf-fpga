# Data Quality Report

## Overall data-quality rating: **Acceptable** (structurally Good, measurement-level unverifiable)

### 1. Completeness — Excellent

| Check | Result |
|---|---|
| Missing values per column | 0 for all 21 columns |
| Rows with any missing value | 0 |
| Malformed-length rows | 0 |
| Non-numeric values in feature columns | 0 |
| Invalid target values | 0 (only `ADHD`, `Control`) |

### 2. Duplicates — Excellent

| Check | Result |
|---|---|
| Exact duplicate rows (excluding first occurrence) | 45 of 2,166,383 (0.002%) |
| Duplicate feature vectors (excluding ID/Class) | 46 (0.002%) |
| Maximum multiplicity of a feature vector | 5 |
| Feature vectors appearing once | 99.998% |
| Duplicate rows within a single subject | Effectively none (repeat factor ≈ 1.00002) |

Duplicate leakage from exact repeats is **negligible**. This does not remove the much larger
near-duplicate problem created by temporal adjacency (see `leakage_risk_report.md`).

### 3. Value validity and measurement artifacts — Concern

- **Quantization:** All values are integers; each channel has only 228–246 distinct levels;
  ~89% of grid steps equal ~35 units. Likely a scaled/quantized transform. Without a data
  dictionary this cannot be validated.
- **Extreme outliers:** Global maxima reach 13,813 while 99th percentiles are typically
  < 1,000. 71 cells across 18 rows have |value| > 5,000. Kurtosis 17.8–47.7 across channels.
  These may be genuine transients, scaling artifacts, or corrupted samples; they cannot be
  adjudicated without domain documentation.
- **Negative values:** 13–22% of values per channel are negative. Physically plausible for
  average-referenced EEG amplitudes but implausible for power measures — which is precisely
  why the missing unit definition matters.
- **Per-channel distribution:** heavy-tailed but roughly centered; no constant or
  near-constant channels (all have > 200 unique levels and non-trivial variance).

### 4. Internal consistency — Good

- `Class` is perfectly consistent within each `ID` (0 subjects with conflicting labels).
- Each `ID` maps to exactly one class (121 subject-class groups for 121 IDs).
- Topographic correlation patterns are physiologically coherent (see `dataset_profile.md` §6).
- File ordering is systematic (class blocks, then subject blocks), not corrupted.

### 5. Feature quality

| Feature group | Assessment |
|---|---|
| 19 EEG channels | Usable as signals; semantic meaning/units unknown; strongly intercorrelated (~0.3–0.8); moderate redundancy |
| `ID` | Identifier, not a feature. Must be used as group key only. Its numeric part correlates with class. |
| `Class` | Target; consistent but provenance undocumented |

No constant, near-constant, impossible, or ID-like features among the 19 numeric channels.
`ID` is the only identifier-like field and must be excluded from modeling.

### 6. Sample-size adequacy

| Metric | Value | Interpretation |
|---|---:|---|
| Observations | 2,166,383 | Abundant but **not independent** |
| Independent subjects | 121 | The effective sample size |
| Subjects per class | 61 / 60 | Near-balanced, modest |
| Subjects per raw feature | ~6.4 | Small; high overfitting risk |
| Rows per subject | 7,983–43,252 | Highly variable; sequential time points |

Classification: **large** in observations, **small** in independent units. This is the central
sample-size trap in this dataset.

### 7. Missingness assessment

Missingness is **negligible (zero)**. No imputation is needed and no missingness-bias analysis
is possible. This is a genuine strength.

### 8. Quality rating rationale

The file is technically clean and internally consistent, which warrants "Acceptable" overall.
It cannot be rated "Good" or "Excellent" because the measurement semantics are undocumented,
quantization and outliers are unverified, and the time-series/subject structure is not marked
in any metadata — all of which directly affect modeling validity.
