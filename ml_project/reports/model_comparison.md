# Model Comparison Report

All results use the **84 training subjects only** (CV) or the frozen 18-subject validation set.
The 19 test subjects were not touched until final evaluation.

## 1. Benchmark — 5-fold StratifiedGroupKFold, default hyperparameters

19 models × 3 feature sets (primary 38, compact 95, rich 380). Full table:
`experiments/benchmark_results.csv`. Top results by balanced accuracy:

| Model | Feature set | Balanced acc | ROC-AUC | F1 |
|---|---|---:|---:|---:|
| LogReg L2 | rich | 0.833 | 0.864 | 0.833 |
| LogReg L1 | compact | 0.810 | 0.884 | 0.814 |
| LDA | rich | 0.810 | 0.859 | 0.826 |
| LinearSVC | rich | 0.810 | 0.859 | 0.814 |
| SVC RBF | rich | 0.810 | 0.865 | 0.810 |
| LightGBM | compact | 0.810 | 0.825 | 0.810 |
| Dummy (stratified) | any | 0.548 | 0.548 | — |

All non-dummy models clearly beat chance; differences among them are small (84 subjects).

## 2. Nested grouped CV — hyperparameters tuned inside each outer fold

5 outer × 3 inner StratifiedGroupKFold; validation scored separately. Full table:
`experiments/tuning_results.csv`.

| Candidate | Nested CV bacc | Nested CV AUC | Validation bacc | Validation AUC |
|---|---:|---:|---:|---:|
| LogReg L2 / rich | 0.810 | 0.864 | 0.611 | 0.630 |
| LogReg L1 / compact | 0.798 | 0.893 | 0.556 | 0.617 |
| RandomForest / rich | 0.798 | 0.843 | 0.556 | 0.605 |
| CatBoost / primary | 0.798 | 0.802 | 0.556 | 0.457 |
| XGBoost / primary | 0.786 | 0.840 | 0.611 | 0.580 |
| LinearSVC / rich | 0.786 | 0.861 | 0.500 | 0.630 |
| LightGBM / compact | 0.774 | 0.799 | 0.556 | 0.568 |
| **SVC RBF / rich** | 0.762 | 0.860 | **0.667** | 0.648 |

Validation accuracy is systematically lower than nested-CV accuracy — with only 18 subjects this
is a high-variance estimate, so a more stable selection CV was run next.

## 3. Selection CV — 5×5 repeated StratifiedGroupKFold on train+validation (102 subjects)

| Candidate | Mean bacc | SD | Mean AUC | SD AUC | Mean F1 |
|---|---:|---:|---:|---:|---:|
| **SVC RBF / rich** | **0.778** | 0.031 | **0.843** | 0.013 | **0.777** |
| LogReg L2 / rich | 0.769 | 0.023 | 0.819 | 0.012 | 0.774 |
| RandomForest / rich | 0.759 | 0.010 | 0.824 | 0.008 | 0.757 |
| LogReg L1 / compact | 0.743 | 0.017 | 0.828 | 0.007 | 0.746 |
| XGBoost / primary | 0.729 | 0.022 | 0.792 | 0.014 | 0.730 |

**Selected final model:** SVC with RBF kernel on rich features
(C=31.43, gamma=0.00434, probability=True), StandardScaler + SelectKBest(k=60) inside the pipeline.

Rationale: highest repeated-CV balanced accuracy *and* AUC, best validation balanced accuracy,
well-calibrated probabilities, tiny model (48 KB), fast inference. Differences from LogReg L2 are
small; SVC was preferred on the pre-specified primary metric.

## 4. Why some models were excluded from final tuning

- QDA, GaussianNB, DecisionTree, KNN, AdaBoost, HistGradientBoosting, SVC-poly: clearly behind the
  leaders in the benchmark (balanced accuracy ≤0.81 and weaker AUC); tuning them would add
  multiple-comparison risk with no plausible gain.
- Deep learning / 1D CNN: the readiness assessment explicitly advises against end-to-end deep
  models on 121 independent subjects; not attempted.

## 5. Figures

`figures/models/benchmark_model_comparison.png`, `nested_cv_vs_validation.png`,
`repeated_cv_stability.png`.

## 6. Relation to the published paper

The paper reports 95.54% on **1,210 row-level test samples**, using Multitaper + MVMD features,
NCA, and a CNN/BiLSTM model. That number is **not comparable** to this project's 0.74 subject-level
test balanced accuracy: (a) different unit of evaluation (samples vs subjects), (b) subject-level
grouping was not reported there, (c) different feature extraction. Under the assessment's leakage
analysis, row-level accuracy on this dataset is expected to be inflated by subject leakage.
We therefore do not treat 95.54% as a target.
