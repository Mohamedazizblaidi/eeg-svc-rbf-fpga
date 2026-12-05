# Dataset Report — EEG ADHD (subject-level ML project)

## 1. Source and documentation

| Item | Value |
|---|---|
| Local file | `Dataset/adhdata.csv` (267,279,775 bytes) |
| SHA-256 | `C9A7262CEFC70688247DB248A2DEFEE3C63AB3E3C2AD0E3189C394CAF2281D73` |
| Rows / columns | 2,166,383 / 21 |
| DOI (supplied by user) | `10.21227/rzfh-zn36` — Shahed University, IEEE DataPort, CC BY |
| License | Creative Commons Attribution |
| Participants | 61 children with ADHD (DSM-IV, psychiatrist diagnosis, Ritalin up to 6 months) and 60 healthy controls (no psychiatric history, epilepsy, or high-risk behavior); boys and girls, ages 7–12 |
| Recording | 10–20 montage, 19 channels, 128 Hz, A1/A2 earlobe reference |
| Task | Visual attention: count cartoon characters (5–16 per image); images shown continuously; recording duration depends on response speed |
| Paper's method | Multitaper + Multivariate VMD features, NCA selection, CNN/pooling/BiLSTM/FC classifier; reported 95.54% on **1,210 test samples** (rows), vs LDA 76.38%, SVM 81.69% |

**Channel-name reconciliation:** documentation lists T3, T4, T5, T6; local CSV uses T7, T8, P7, P8 — the modern 10–20 equivalents. Mapped as T3→T7, T4→T8, T5→P7, T6→P8. No data were renamed.

## 2. Readiness assessment applied

`dataset_assessment/` verdict: **CONDITIONALLY READY** — subject-level exploratory research only.
Its must-fix actions were applied as follows:

| Must-fix | How applied |
|---|---|
| One row per subject | 2.16M rows aggregated into 121 subject rows (`subject_features.csv`) |
| Documentation | Supplied by user (above): DSM-IV diagnosis, age 7–12, 128 Hz, reference, task |
| Grouped CV, never random row split | `StratifiedGroupKFold` with `groups=ID` throughout |
| Drop ID and row order | `ID` used only as group key; no row-index feature |
| Acquisition confound | Single site/protocol; recording duration is task-performance dependent and **excluded as a feature**; residual confound documented |
| Small-N overfitting control | Pre-specified compact feature sets, strong regularization, nested grouped CV, 5×5 repeated grouped CV |

## 3. Structure and quality

- 121 independent subjects; 61 ADHD / 60 Control (balanced at subject level).
- Rows per subject 7,983–43,252 → recording duration 62.4–337.9 s (median: ADHD 143.7 s, Control 122.1 s). This is explained by the documented task protocol, and is **not** used as a model feature.
- Zero missing values; 45 exact duplicate rows (0.002%); consistent class per subject.
- Values are integer-quantized (~230 levels/channel); amplitude unit remains undocumented, so all engineered features are scale-tolerant or relative.
- Row-level class imbalance (55.7/44.3) is a recording-length artifact; subject level is 50.4/49.6.

## 4. Leakage audit (re-confirmed)

| Type | Status | Control |
|---|---|---|
| Subject | Critical risk | One row per subject; grouped CV; frozen subject-level test split |
| Metadata (ID, row order) | High risk | ID/row index never used as features |
| Temporal | High risk if row-level | Aggregation before modeling; no sequence prediction attempted |
| Acquisition | High, partially unresolved | Same site/device/protocol for all; task-duration confound excluded; still ungeneralizable externally |
| Preprocessing | Moderate | Scaler/SelectKBest inside every CV fold and final pipeline |
| Duplicates | Low | 45 exact duplicates are negligible; no subject repeats across splits |

## 5. Feature engineering

For each of 19 channels: log std, log MAD, skewness, kurtosis, zero-crossing rate, lag-1/2/5
autocorrelation, Hjorth mobility/complexity, five relative band powers (1–4, 4–8, 8–13,
13–30, 30–50 Hz via Welch PSD), log total power, spectral entropy, peak frequency, spectral
centroid; plus 20 channel-averaged globals = **380 subject-level features**.

Pre-defined feature sets: `primary` (38), `compact` (95), `rich` (380). No target-dependent
selection was performed outside CV folds.

## 6. EDA highlights

- Strong subject-level univariate effects: |Cohen's d| up to 1.08 (P7 log std, P7 spectral entropy),
  consistent across channels (acf1 d≈+0.5 to +0.98; log-variance d≈−0.5 to −1.1).
- Channel correlations follow 10–20 topology; PCA/t-SNE show partial class clustering.
- 32/121 subjects have at least one feature with |robust z|>5 (kept — no automatic deletion).

Figures: `figures/dataset/`, `figures/distributions/`, `figures/correlations/`.
Tables: `reports/tables/eda_summary.json`, `subject_univariate_effect_sizes.csv`,
`subject_feature_descriptives.csv`.
