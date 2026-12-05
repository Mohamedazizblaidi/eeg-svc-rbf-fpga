# Representativeness, Distribution Shift & Temporal Validity

## 1. Population coverage — **Unknown**

No demographic or clinical metadata is present:

| Attribute | Available? |
|---|---|
| Age | No |
| Sex / gender | No |
| Geographic scope | No |
| Ethnicity | No |
| Site / institution | No |
| Device / manufacturer | No |
| Acquisition protocol | No |
| Collection period / timestamps | No |
| Diagnostic criteria / severity | No |
| Medication status | No |
| Comorbidity | No |

Consequently, representativeness **cannot be assessed**. This is an INSUFFICIENT-INFORMATION
sub-finding, not evidence of a representative sample.

## 2. Sampling and selection bias

- 121 subjects, near-balanced by class (61/60), but the sampling frame is unknown.
- Subject IDs cluster by class in numeric ranges (IDs 1–25 all ADHD, 51–150 mostly Control,
  301+ all Control), suggesting cohort-wise enrollment or编号 assignment rather than random
  sampling. This is consistent with **selection bias** but cannot be confirmed.
- Recording lengths differ substantially by class (ADHD median 18,389 rows vs Control 15,629).
  If recording length reflects protocol differences or data quality, the two groups may not be
  comparable — a form of **spectrum / ascertainment bias**.

## 3. Generalization and distribution shift

- **Site / device shift:** unknown because site and device are unrecorded. A model trained here
  cannot be expected to transfer to another device or site without external validation.
- **Covariate shift:** cannot be measured without demographics.
- **Label shift:** row-level class balance (55.7/44.3) differs from subject-level (50.4/49.6)
  purely because of recording length — an artifact, not a real prevalence difference.
- **Concept drift:** no timestamps, so temporal drift cannot be evaluated.
- **Domain shift:** likely high between this undocumented source and any external clinical setting.

## 4. Temporal validity

- No timestamps or dates are present. Collection period, gaps, protocol changes, and device
  changes are all unknown.
- Rows are ordered within each subject block and lag-1 autocorrelation is high (0.62–0.97),
  so the rows form a time series; but without time metadata no chronological validation can be
  built.
- Random splitting is invalid for temporal reasons as well as subject reasons (see
  `leakage_risk_report.md`). At the subject level, chronological analysis is impossible.

## 5. Homogeneity vs diversity

The cohort appears **moderately homogeneous in measurement setup** (single undocumented source,
shared 19-channel montage, tightly matched distributional shapes across subjects: subject ICC
≈ 0.0007, i.e. almost no between-subject variation in channel means). Low between-subject
variation means the dataset offers little opportunity to learn robust, subject-invariant
features. Diversity in demographics, sites, devices, and severity is unknown.

## 6. Biomedical / healthcare-specific assessment

| Question | Finding |
|---|---|
| Patient-level independence | Violated at row level; valid only after subject aggregation |
| Repeated measurements | Yes — thousands per subject |
| Clinical ground truth | Provenance undocumented |
| Disease prevalence | Not a population sample; balance is by design/artifact |
| Demographic representation | Unknown |
| Site diversity | Unknown |
| Device diversity | Unknown |
| Acquisition protocol | Unknown |
| Clinical measurement validity | Cannot be established |
| Missing clinical metadata | Severe |
| Class imbalance | Negligible at subject level |
| Spectrum / selection bias | Possible, unquantifiable |
| External validity | Unestablished |

### Distinctions that must not be conflated

- **Technically trainable:** Yes — the file can be read and arrays can be fed to an algorithm.
- **Scientifically suitable:** Conditionally — only for subject-level, grouped, exploratory research.
- **Clinically relevant:** Not established — no clinical metadata or external validation.
- **Clinically deployable:** No — this dataset alone can never justify deployment.

## 7. Verdict

Representativeness is **unknown / unassessable** due to missing metadata. Because distribution
shift and acquisition confounding cannot be ruled out, generalization beyond this single source
must be treated as unproven. External validation is a prerequisite for any real-world claim.
