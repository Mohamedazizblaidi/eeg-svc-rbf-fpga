# 2. The Data and the Question

## What data did we have?

A file called `Dataset/adhdata.csv`:

| Fact | Value |
|---|---|
| Rows | 2,166,383 |
| Columns | 21 |
| Subjects | 121 |
| ADHD / Control | 61 / 60 |
| Age range | 7–12 years |
| EEG channels | 19 |
| Sampling rate | 128 Hz |
| Task | visual attention |
| Missing values | 0 |
| Exact duplicate rows | 45 (0.002%) |

Original data was never modified. Its SHA-256 is recorded in `config.yaml`.

## Why not just classify each row?

Because the label belongs to the **person**, not to each EEG row. Each subject contributes
thousands of consecutive rows that all carry the same label and are strongly correlated.

If you randomly split rows, the same person ends up in both training and testing. The model then
"recognises" the person instead of learning ADHD-related signal patterns. That is **leakage**,
and it gives fake high scores.

So we did the scientifically correct thing:
- one summary row per subject,
- group-aware cross-validation (`StratifiedGroupKFold` by subject ID),
- subject IDs and row numbers removed from features,
- test subjects frozen before any fitting.

## What did we feed the model?

From each subject's EEG we computed 380 summary features (variability, autocorrelation,
frequency-band powers, entropy, and similar statistics). A selector then kept the **60 best**
features. Those 60 numbers are exactly what the hardware receives.

## What was the question?

Binary classification at the subject level:

```
Is this subject ADHD (1) or Control (0)?
```

Primary metric: **balanced accuracy** (it treats both groups fairly even though the classes are
not perfectly equal). Secondary metrics: ROC-AUC, F1, precision, recall, MCC.

## Honest caveats about the data (say these if asked)

- The meaning of the 19 numeric columns is **undocumented** — units and preprocessing are unknown.
- Values are coarsely quantised and contain extreme outliers. We handled this with robust,
  scale-free features instead of deleting data.
- Single site, no external cohort, no demographic or medication metadata.
- The dataset assessment called it **CONDITIONALLY READY for subject-level research only** —
  not ready for clinical use.

Research flag only — never a diagnosis, not a medical device.
