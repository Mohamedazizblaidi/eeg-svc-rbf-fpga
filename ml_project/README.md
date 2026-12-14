# EEG ADHD — Subject-Level ML Project

Reproducible subject-level binary classification (ADHD vs Control) from 19-channel EEG.

**Verdict applied:** `dataset_assessment/` = CONDITIONALLY READY (research only). The mandatory
pre-flight gate report is at `reports/assessment_gate_report.md`; it is a historical checkpoint.
The model was subsequently trained and evaluated under subject-level grouped validation (see
`dataset_report.md` and `reports/final_report.md`).

Participant-level intermediate data, split files, test predictions, and individual explanation
tables are generated locally and ignored by Git. They are intentionally not part of this release.

## Key results

| Item | Value |
|---|---|
| Independent subjects | 121 (61 ADHD / 60 Control), split 84/18/19 train/val/test by subject |
| Features | 380 engineered subject-level features (3 pre-defined sets: 38/95/380) |
| Best model | SVC-RBF on rich features (C=31.43, gamma=0.00434), SelectKBest k=60 |
| Repeated grouped CV (102 subjects) | balanced accuracy 0.778 ± 0.031, ROC-AUC 0.843 ± 0.013 |
| Validation (18 subjects) | balanced accuracy 0.667, ROC-AUC 0.648 |
| **Test (19 subjects, evaluated once)** | **balanced accuracy 0.739, ROC-AUC 0.733, F1 0.737** |
| Training time / inference / size | 0.017 s / 0.09 ms / 47.6 KB |

No clinical claim is made. The paper's 95.54% is row-level and not comparable.

## Reproduce

```bash
python src/data/build_subject_table.py
python src/data/split.py
python src/visualization/eda.py
python src/models/benchmark.py
python src/models/tuning.py
python src/models/repeated_selection_cv.py
python src/models/finalize.py
python src/explainability/explain.py
python src/visualization/model_figures.py
```

## Inference

```bash
python src/inference/predict.py --input <raw_eeg_for_one_subject.csv>
python src/inference/predict.py --input <subject_features.csv> --mode features
```

Input for `--mode raw`: a locally supplied CSV containing the 19 channel columns (T3/T4/T5/T6
aliases accepted as T7/T8/P7/P8) for one subject, ≥64 samples. Output: JSON with class and
P(ADHD). Do not commit the input or resulting individual prediction.

## Layout

- `config.yaml`, `requirements.txt` — configuration and environment
- `data/` — raw (not copied), interim, splits
- `src/` — data, features, models, evaluation, explainability, visualization, inference
- `models/best_model/`, `models/exported/` — final artifacts
- `experiments/` — benchmark, nested tuning, repeated CV, learning/validation curves, logs
- `figures/` — dataset, distributions, correlations, models, evaluation, explainability
- `reports/` — `dataset_report.md`, `model_comparison.md`, `final_report.md`, tables
- `predictions/` — ignored local test predictions

## Documentation

Read `reports/final_report.md` for the full 21-section report and limitations.
