---
name: machine-learning-project
description: >
  General-purpose machine learning engineering skill for coding agents.
  Use when an agent is launched inside a dataset workspace and must build
  a complete, reproducible ML project from the existing dataset, including
  dataset audit, EDA, preprocessing, feature engineering, model benchmarking,
  hyperparameter optimization, comprehensive evaluation, figures,
  explainability, final model export, inference, and documentation.
---

# Machine Learning Project Skill

## 1. Purpose

This skill defines a complete, reproducible, general-purpose machine learning workflow for coding agents.

It applies to:

- Tabular machine learning
- Biomedical datasets
- Healthcare ML
- Binary classification
- Multiclass classification
- Multilabel classification
- Regression
- Time-series machine learning
- Signal-derived features
- Clinical datasets
- Scientific datasets
- Sensor datasets
- Medical AI datasets
- Classical ML benchmarking
- Lightweight ML intended for CPU/edge deployment

The objective is:

> Produce the strongest scientifically valid model possible while maintaining reproducibility, preventing data leakage, thoroughly evaluating performance, generating comprehensive relevant visualizations, and producing a usable final artifact.

The agent must not stop merely because one model trains successfully or because an acceptable accuracy is obtained.

---

# 2. Starting-State Assumption

The user normally launches the coding agent **inside the folder containing the dataset**.

Typical starting state:

```text
project_folder/
└── dataset.csv
```

The dataset may instead consist of one or more supported files, for example:

```text
.csv
.xlsx
.xls
.parquet
.json
.jsonl
.pkl
.mat
.npy
.npz
```

or domain-specific data such as:

```text
DICOM
NIfTI
EDF
WAV
image datasets
```

The agent MUST inspect the directory before making assumptions.

## Critical data-preservation rule

Existing dataset files are source data.

The agent MUST:

- Never delete the original dataset.
- Never overwrite the original dataset.
- Never rename the original dataset without explicit permission.
- Never modify the original dataset in place.
- Never move the original dataset unless explicitly instructed.
- Never use the test set for model selection.
- Never silently discard existing user work.

All generated work should be placed inside:

```text
ml_project/
```

unless the user explicitly requests another structure.

---

# 3. Initial Inspection

Before writing substantial code, inspect:

- Current working directory
- All files
- File sizes
- File extensions
- Dataset structure
- Existing scripts
- Existing notebooks
- Existing models
- Existing results
- Existing documentation
- Existing configuration
- Available compute resources
- Python environment
- Installed ML libraries

Determine:

```text
What data exists?
What format is it?
How large is it?
What has already been done?
What must be preserved?
What is the likely ML task?
What is missing?
```

Do not restart an existing workflow unnecessarily.

---

# 4. Create the ML Workspace

If no suitable ML project structure exists, create:

```text
project_folder/
│
├── original_dataset.csv
│
└── ml_project/
    ├── README.md
    ├── requirements.txt
    ├── config.yaml
    │
    ├── data/
    │   ├── raw/
    │   ├── interim/
    │   ├── processed/
    │   └── splits/
    │
    ├── src/
    │   ├── data/
    │   │   ├── load_data.py
    │   │   ├── audit.py
    │   │   ├── split.py
    │   │   └── validation.py
    │   │
    │   ├── preprocessing/
    │   │   ├── preprocess.py
    │   │   └── pipelines.py
    │   │
    │   ├── features/
    │   │   └── engineering.py
    │   │
    │   ├── models/
    │   │   ├── baselines.py
    │   │   ├── classical_ml.py
    │   │   ├── boosting.py
    │   │   ├── training.py
    │   │   └── tuning.py
    │   │
    │   ├── evaluation/
    │   │   ├── metrics.py
    │   │   ├── evaluation.py
    │   │   ├── error_analysis.py
    │   │   └── calibration.py
    │   │
    │   ├── explainability/
    │   │   └── explain.py
    │   │
    │   ├── inference/
    │   │   └── predict.py
    │   │
    │   └── visualization/
    │       └── plots.py
    │
    ├── notebooks/
    │   ├── 01_dataset_audit.ipynb
    │   ├── 02_eda.ipynb
    │   ├── 03_preprocessing.ipynb
    │   ├── 04_feature_engineering.ipynb
    │   ├── 05_baseline_models.ipynb
    │   ├── 06_model_benchmark.ipynb
    │   ├── 07_hyperparameter_tuning.ipynb
    │   ├── 08_final_evaluation.ipynb
    │   └── 09_explainability.ipynb
    │
    ├── models/
    │   ├── candidates/
    │   ├── checkpoints/
    │   ├── best_model/
    │   └── exported/
    │
    ├── experiments/
    │   ├── experiment_log.csv
    │   ├── benchmark_results.csv
    │   ├── tuning_results.csv
    │   └── configs/
    │
    ├── figures/
    │   ├── dataset/
    │   ├── distributions/
    │   ├── correlations/
    │   ├── preprocessing/
    │   ├── models/
    │   ├── evaluation/
    │   ├── explainability/
    │   └── errors/
    │
    ├── predictions/
    ├── reports/
    │   ├── dataset_report.md
    │   ├── model_comparison.md
    │   ├── final_report.md
    │   └── tables/
    │
    └── logs/
```

Adapt the structure if the project requires a different organization.

---

# 5. Dataset Discovery

Automatically discover the dataset rather than assuming a filename.

If multiple candidate datasets exist:

1. Identify all candidates.
2. Determine their structure.
3. Determine whether they are related.
4. Avoid arbitrarily choosing one.
5. Use the most appropriate dataset or combination.
6. Document the decision.

For tabular data, determine:

- Number of rows
- Number of columns
- Feature names
- Data types
- Candidate target columns
- Identifier columns
- Numeric features
- Categorical features
- Boolean features
- Date/time features
- Constant features
- Near-constant features

---

# 6. Determine the ML Task

Automatically determine whether the problem is:

```text
Binary Classification
Multiclass Classification
Multilabel Classification
Regression
Time-Series Forecasting
Ranking
Anomaly Detection
Clustering
Dimensionality Reduction
```

Do not assume classification simply because labels exist.

Inspect:

- Target cardinality
- Target type
- Label distribution
- Dataset documentation
- Existing metadata
- Feature/target relationships

If the target is ambiguous, investigate before training.

---

# 7. Dataset Audit

Perform a complete audit.

Analyze:

- Dataset dimensions
- Data types
- Missing values
- Duplicate rows
- Duplicate subjects/patients if identifiable
- Unique values
- Cardinality
- Constant columns
- Near-constant columns
- Invalid values
- Impossible values
- Outliers
- Class distribution
- Target distribution
- Identifier columns
- Potential leakage columns

Generate a machine-readable dataset summary and:

```text
reports/dataset_report.md
```

---

# 8. Data Leakage Detection

Leakage detection is mandatory.

Investigate:

## Target leakage

Determine whether any feature directly or indirectly contains target information.

## Temporal leakage

For temporal datasets, ensure future information is not used to predict the past.

## Patient/subject leakage

For biomedical data, determine whether multiple records belong to the same patient/subject.

If groups exist, use appropriate strategies such as:

```text
GroupKFold
StratifiedGroupKFold
GroupShuffleSplit
```

## Preprocessing leakage

Never fit learned transformations on the complete dataset before splitting.

This includes:

- Scalers
- Imputers
- Feature selectors
- Encoders
- PCA
- Oversamplers
- Target encoders

These must be fitted only on training data or inside the cross-validation pipeline.

---

# 9. Train/Validation/Test Strategy

Choose a scientifically appropriate strategy.

Typical split:

```text
Training:   70–80%
Validation: 10–15%
Test:       10–20%
```

For small datasets, use cross-validation appropriately.

For classification:

```text
StratifiedKFold
```

For grouped biomedical data:

```text
StratifiedGroupKFold
GroupKFold
```

For temporal data:

```text
TimeSeriesSplit
```

The final test set must remain untouched until final evaluation.

Record:

- Random seed
- Split strategy
- Fold count
- Dataset version
- Feature version
- Grouping strategy
- Temporal strategy if applicable

---

# 10. Exploratory Data Analysis

Perform comprehensive EDA appropriate to the dataset.

## Numerical features

Generate relevant:

- Histograms
- KDE plots when appropriate
- Box plots
- Violin plots
- Distribution statistics
- Quantiles
- Skewness
- Kurtosis

## Categorical features

Generate:

- Frequency tables
- Bar plots
- Cardinality analysis
- Rare-category analysis

## Target

Generate:

- Class distribution
- Class percentages
- Imbalance ratio
- Per-class counts

## Relationships

Generate relevant:

- Correlation heatmap
- Feature-target relationships
- Pair plots for manageable feature counts
- Feature distributions by class
- Grouped box plots
- Grouped violin plots

For very large feature sets, prioritize informative automated analyses instead of generating thousands of meaningless plots.

---

# 11. Missing Data Analysis

Determine:

- Missing percentage per feature
- Missing percentage per sample
- Missingness patterns
- Features with excessive missingness
- Relationship between missingness and target where appropriate

Evaluate appropriate strategies:

```text
Mean
Median
Mode
Constant
KNN Imputation
Iterative Imputation
Model-based imputation
```

Generate relevant:

- Missing-value bar plot
- Missingness heatmap
- Before/after missingness comparison

Do not use unnecessarily complex imputation when a simpler method is scientifically justified.

---

# 12. Data Cleaning

Perform only justified cleaning.

Possible operations:

- Remove exact duplicates
- Handle invalid values
- Normalize units
- Fix inconsistent categories
- Handle missing values
- Remove constant features
- Remove obvious identifiers
- Correct data types
- Handle impossible measurements

Every modification must be documented.

---

# 13. Outlier Analysis

Investigate outliers using appropriate methods:

- IQR
- Z-score
- Robust statistics
- Isolation Forest where appropriate

Do not automatically delete outliers.

Determine whether an outlier is:

```text
Measurement error
Data-entry error
Rare legitimate observation
Clinically meaningful extreme
```

Generate appropriate outlier visualizations.

---

# 14. Feature Engineering

Consider relevant transformations such as:

- Standardization
- Normalization
- Robust scaling
- Log transformations
- Ratios
- Differences
- Interactions
- Polynomial features
- Aggregations
- Domain-specific features
- Frequency-domain features
- Statistical signal features
- Temporal features

For biomedical signals, consider appropriate features such as:

```text
Mean
Median
STD
Variance
RMS
Peak
Peak-to-peak
Skewness
Kurtosis
Entropy
Zero-crossing rate
Dominant frequency
Band power
Spectral entropy
```

Only use features justified by the problem.

---

# 15. Feature Selection

Evaluate appropriate approaches.

## Filter methods

- Variance threshold
- Correlation filtering
- Mutual information
- ANOVA
- Chi-square where appropriate

## Embedded methods

- L1 regularization
- Tree-based importance
- Gradient boosting importance

## Wrapper methods

- Recursive Feature Elimination
- RFECV

## Explainability-based analysis

- Permutation importance
- SHAP importance

Any target-dependent feature selection must happen inside the training/CV pipeline.

---

# 16. Baseline Models

Always establish simple baselines.

## Classification

Evaluate when appropriate:

```text
DummyClassifier
Logistic Regression
Decision Tree
Random Forest
```

## Regression

Evaluate:

```text
DummyRegressor
Linear Regression
Ridge
Decision Tree
Random Forest
```

The baseline establishes whether more complex models provide meaningful improvement.

---

# 17. Model Benchmark

For tabular classification, evaluate appropriate models from:

```text
Logistic Regression
LDA
QDA
Naive Bayes
KNN
Decision Tree
Random Forest
Extra Trees
Gradient Boosting
AdaBoost
HistGradientBoosting
SVM
XGBoost
LightGBM
CatBoost
```

For regression:

```text
Linear Regression
Ridge
Lasso
ElasticNet
Decision Tree
Random Forest
Extra Trees
Gradient Boosting
HistGradientBoosting
SVR
XGBoost
LightGBM
CatBoost
```

Do not blindly run algorithms that are inappropriate for the dataset.

The agent should explain why an algorithm was excluded when exclusion is technically meaningful.

---

# 18. SVM

Where appropriate, evaluate:

```text
Linear
RBF
Polynomial
```

Tune:

```text
C
gamma
kernel
degree
class_weight
```

Scale features appropriately.

---

# 19. XGBoost

Where available and appropriate, tune:

```text
n_estimators
max_depth
learning_rate
subsample
colsample_bytree
min_child_weight
gamma
reg_alpha
reg_lambda
```

Use early stopping where appropriate.

---

# 20. LightGBM

Where available and appropriate, tune:

```text
num_leaves
max_depth
learning_rate
n_estimators
min_child_samples
subsample
colsample_bytree
reg_alpha
reg_lambda
```

Monitor overfitting.

---

# 21. CatBoost

Where appropriate, tune:

```text
depth
learning_rate
iterations
l2_leaf_reg
random_strength
bagging_temperature
```

Consider CatBoost especially when categorical features are present.

---

# 22. Hyperparameter Optimization

Do not rely exclusively on default parameters.

Use appropriate methods:

```text
GridSearchCV
RandomizedSearchCV
Optuna
Bayesian optimization
```

Use randomized or Bayesian search when the parameter space is large.

Record every experiment:

```text
model
parameters
CV score
validation score
training score
runtime
notes
```

Save:

```text
experiments/tuning_results.csv
```

Avoid excessive redundant searches.

---

# 23. Class Imbalance

Check class balance before training.

Where justified, evaluate:

```text
class_weight
Random oversampling
Random undersampling
SMOTE
Borderline-SMOTE
ADASYN
SMOTEENN
```

Oversampling and related methods must happen inside training folds.

Never oversample the test set.

Do not optimize only for accuracy on imbalanced data.

---

# 24. Classification Metrics

Calculate all relevant metrics.

## Core

```text
Accuracy
Balanced Accuracy
Precision
Recall
F1-score
```

## Probability-based

```text
ROC-AUC
PR-AUC
Average Precision
Log Loss
Brier Score
```

## Additional

```text
Matthews Correlation Coefficient
Cohen's Kappa
Specificity
Sensitivity
Negative Predictive Value
Positive Predictive Value
```

For multiclass problems, report:

```text
Macro
Micro
Weighted
Per-class
```

where appropriate.

---

# 25. Regression Metrics

Calculate appropriate metrics:

```text
MAE
MSE
RMSE
R²
Adjusted R²
MAPE
SMAPE
Median Absolute Error
Explained Variance
```

Do not use MAPE when zero or near-zero targets make it inappropriate.

---

# 26. Confusion Matrix Analysis

For classification, generate:

```text
Confusion Matrix
Normalized Confusion Matrix
Per-class confusion analysis
```

Analyze:

- Which classes are confused?
- Which classes are easiest?
- Which classes are hardest?
- Which errors are systematic?

---

# 27. ROC Analysis

For binary classification, generate:

```text
ROC curve
AUC
```

For multiclass classification, generate where appropriate:

```text
One-vs-Rest ROC
Macro-average ROC
Micro-average ROC
Per-class ROC
```

---

# 28. Precision-Recall Analysis

Generate:

```text
Precision-Recall curve
Average Precision
Per-class PR curves
```

This is particularly important for imbalanced biomedical datasets.

---

# 29. Threshold Optimization

Do not automatically assume:

```text
threshold = 0.5
```

Investigate appropriate operating points using:

```text
Precision
Recall
F1
Sensitivity
Specificity
Youden's J
```

Generate threshold-performance curves when applicable.

---

# 30. Calibration

For probabilistic classifiers, evaluate:

```text
Calibration curve
Brier score
Expected calibration error where appropriate
```

When justified, evaluate:

```text
Platt scaling
Isotonic regression
```

Do not claim calibrated probabilities without actually testing calibration.

---

# 31. Learning Curves

Generate learning curves for important final/candidate models.

Show:

```text
Training performance
Validation performance
```

Use them to diagnose:

```text
Underfitting
Overfitting
Data limitations
```

---

# 32. Validation Curves

For important hyperparameters, generate validation curves.

Examples:

```text
C
gamma
max_depth
n_estimators
learning_rate
regularization
```

Only generate curves that are meaningful for the selected algorithms.

---

# 33. Error Analysis

Perform systematic error analysis.

Identify:

```text
False positives
False negatives
Misclassified classes
High-confidence wrong predictions
Low-confidence predictions
Outliers
Poor-performing subgroups
```

Create an error table containing where possible:

```text
sample ID
true label
predicted label
prediction probability
confidence
relevant features
```

Analyze systematic patterns.

---

# 34. Confidence Analysis

Analyze:

- Prediction confidence
- Correct vs incorrect confidence
- Confidence distribution
- Confidence by class
- High-confidence errors

Generate relevant confidence plots.

A model that is highly confident while wrong requires special attention.

---

# 35. Feature Importance

For tree-based models, generate:

```text
Feature importance
Permutation importance
```

For linear models, analyze:

```text
Coefficient magnitude
```

For boosting models, analyze available importance measures such as:

```text
Gain
Split importance
Permutation importance
```

---

# 36. SHAP Explainability

When computationally practical, use SHAP.

Generate relevant:

```text
SHAP global importance
SHAP bar plot
SHAP beeswarm plot
SHAP summary plot
SHAP dependence plots
SHAP waterfall plots
```

For individual predictions, explain why the model produced a prediction.

SHAP is an explanation method and must not be interpreted as proof of causality.

---

# 37. Dimensionality Reduction

When useful, evaluate:

```text
PCA
t-SNE
UMAP
```

Generate 2D visualizations colored by:

```text
Target
Predicted class
Correct/incorrect
```

These are diagnostic visualizations and must not be interpreted as proof of generalization.

---

# 38. Model Comparison

Create a unified comparison table.

For classification:

```text
Model
Accuracy
Balanced Accuracy
Precision
Recall
F1
ROC-AUC
PR-AUC
MCC
Kappa
Training Time
Inference Time
Model Size
```

For regression:

```text
Model
MAE
MSE
RMSE
R²
MAPE
Training Time
Inference Time
Model Size
```

Rank according to the project's primary metric while preserving all important metrics.

---

# 39. Statistical Comparison

When feasible, compare important competing models using appropriate statistical procedures.

Possible methods include:

```text
Paired cross-validation comparisons
Bootstrap confidence intervals
McNemar's test
DeLong's test for ROC-AUC where applicable
```

Do not use inappropriate statistical tests merely to produce a p-value.

Tiny performance differences should not automatically be treated as meaningful.

---

# 40. Confidence Intervals

Where practical, calculate confidence intervals for important metrics.

Prefer:

```text
Bootstrap confidence intervals
```

Report:

```text
Metric
Estimate
95% CI
```

---

# 41. Computational Benchmark

Measure when feasible:

```text
Training time
Inference time
Peak memory
Model size
CPU usage
```

For edge deployment, additionally evaluate:

```text
Batch=1 latency
CPU inference
Memory footprint
Serialized model size
Throughput
```

---

# 42. Final Model Selection

Select the final model based on:

```text
Primary metric
Secondary metrics
Cross-validation stability
Generalization
Error profile
Calibration
Complexity
Inference speed
Memory requirements
Deployment constraints
Interpretability
```

Do not select solely on training accuracy.

---

# 43. Ensemble Models

When appropriate, evaluate:

```text
Voting
Soft voting
Hard voting
Stacking
Blending
```

Use an ensemble only when it provides meaningful improvement under proper validation.

Never use the test set to select ensemble components.

---

# 44. Final Training and Test Evaluation

After selecting the final model:

1. Freeze the methodology.
2. Keep the test set untouched.
3. Train the final pipeline using the allowed training data.
4. Apply finalized preprocessing and feature engineering.
5. Evaluate once on the untouched test set.
6. Save the complete model pipeline.

Whenever possible, save:

```text
preprocessing → feature engineering → model
```

as one reproducible inference pipeline.

---

# 45. Final Model Artifacts

Create:

```text
models/best_model/
├── model.pkl
├── model.joblib
├── metadata.json
├── feature_names.json
├── metrics.json
└── config.yaml
```

Only create formats appropriate to the model.

When deployment requires it, consider:

```text
ONNX
TFLite
PMML
```

---

# 46. Inference Pipeline

Create a standalone inference script such as:

```bash
python src/inference/predict.py --input sample.csv
```

It must:

1. Load the final pipeline.
2. Validate input.
3. Apply preprocessing.
4. Generate predictions.
5. Generate probabilities where supported.
6. Return structured results.
7. Handle invalid input gracefully.

Test the inference pipeline with unseen samples.

---

# 47. Robustness Testing

Where appropriate, test:

- Missing values
- Slight feature perturbations
- Outliers
- Distribution shifts
- Unexpected categories
- Boundary values
- Duplicate samples
- Invalid input

For biomedical applications, evaluate meaningful subgroups where the data permits.

---

# 48. Required Figures

Generate every figure relevant to the dataset and task.

For a typical tabular classification project, this should include as applicable:

## Dataset

```text
Target distribution
Missing-value analysis
Feature distributions
Categorical distributions
Outlier plots
Correlation heatmap
```

## Feature analysis

```text
Feature-target relationships
Feature importance
Permutation importance
SHAP summary
```

## Model analysis

```text
Model comparison
Learning curves
Validation curves
Training vs validation performance
```

## Classification

```text
Confusion matrix
Normalized confusion matrix
ROC curves
Precision-recall curves
Calibration curve
Threshold analysis
Per-class metrics
```

## Error analysis

```text
Prediction confidence
Correct vs incorrect confidence
Error distribution
High-confidence errors
```

## Dimensionality reduction

When useful:

```text
PCA
t-SNE
UMAP
```

Save figures under:

```text
figures/
```

using descriptive filenames.

Examples:

```text
figures/evaluation/confusion_matrix_xgboost.png
figures/evaluation/roc_curve_models.png
figures/explainability/shap_summary_xgboost.png
```

Do not generate meaningless plots just to increase the figure count.

---

# 49. Figure Quality

Figures must:

- Have descriptive titles
- Have labeled axes
- Include units where applicable
- Include legends when necessary
- Use readable fonts
- Avoid overlapping labels
- Use appropriate scales
- Be saved at sufficient resolution
- Be reproducible from code
- Use consistent naming

---

# 50. Experiment Tracking

Record every important experiment.

Minimum fields:

```text
experiment_id
timestamp
model
dataset_version
features
preprocessing
hyperparameters
CV score
validation score
test score
training time
inference time
notes
```

Save:

```text
experiments/experiment_log.csv
experiments/benchmark_results.csv
experiments/tuning_results.csv
```

Never overwrite useful previous experiments.

---

# 51. Reproducibility

Record:

```text
Python version
Operating system
Library versions
Random seeds
Dataset version
Dataset hash where possible
Feature list
Preprocessing configuration
Model parameters
Training configuration
```

Create:

```text
config.yaml
metadata.json
```

The project should be reproducible by another agent without relying on conversation history.

---

# 52. Biomedical / Healthcare ML Requirements

For biomedical or healthcare datasets, additionally investigate:

```text
Patient leakage
Subject leakage
Site/hospital leakage
Temporal leakage
Class imbalance
Population imbalance
Measurement variability
Missingness mechanisms
Dataset shift
External validity
```

Clearly distinguish:

```text
Machine-learning performance
Research performance
Clinical performance
```

Do not claim clinical effectiveness or clinical readiness from a single benchmark dataset unless appropriate evidence supports it.

---

# 53. Lightweight / Edge ML

If deployment is intended for:

```text
Raspberry Pi
Laptop CPU
Embedded system
Mobile device
Edge device
```

benchmark:

```text
Model size
RAM usage
Inference latency
CPU utilization
Batch=1 inference
```

Consider:

```text
Quantization
Pruning
Feature reduction
ONNX
TFLite
```

Prefer lightweight models when performance is comparable.

---

# 54. Resource Constraints

If no GPU is available, prioritize efficient CPU-compatible methods such as:

```text
scikit-learn
XGBoost
LightGBM
CatBoost
CPU-based PyTorch/TensorFlow where necessary
```

Use:

- Parallel CPU processing
- Early stopping
- Efficient CV
- Reasonable hyperparameter spaces
- Caching where useful

Do not spend excessive compute on redundant experiments.

---

# 55. Failure Recovery

If performance is poor, do not immediately conclude that the dataset is unusable.

Investigate:

```text
Data quality
Target definition
Class imbalance
Leakage
Feature quality
Scaling
Feature selection
Hyperparameters
Model assumptions
Label noise
Subject-level variability
Train/test distribution
```

Then perform controlled experiments.

If performance remains low, document the limitation honestly.

---

# 56. Accuracy Target Handling

If the user specifies a target such as:

```text
>80%
>85%
>90%
```

attempt to improve performance systematically using legitimate methods:

```text
Data quality
Leakage verification
Feature engineering
Feature selection
Class balancing
Model comparison
Hyperparameter optimization
Cross-validation
Threshold optimization
Ensembling where justified
```

Never:

- Leak labels
- Duplicate samples across splits
- Tune against the test set
- Manipulate labels
- Select the test set after seeing results
- Artificially inflate metrics

If the target cannot be achieved legitimately, report:

```text
Best valid performance
Why the target was not reached
What was attempted
What additional data or methodology may be required
```

---

# 57. Final Report

Create:

```text
reports/final_report.md
```

with:

```text
1. Project Overview
2. Dataset
3. Problem Definition
4. Data Quality
5. Leakage Analysis
6. Preprocessing
7. Feature Engineering
8. Feature Selection
9. Baseline Models
10. Model Benchmark
11. Hyperparameter Optimization
12. Cross-Validation
13. Final Evaluation
14. Error Analysis
15. Explainability
16. Computational Performance
17. Final Model
18. Inference
19. Limitations
20. Reproducibility
21. Future Improvements
```

---

# 58. Required Final Project Structure

At completion, the project should approximately contain:

```text
project_folder/
│
├── original_dataset.csv
│
└── ml_project/
    │
    ├── README.md
    ├── requirements.txt
    ├── config.yaml
    │
    ├── data/
    │
    ├── src/
    │   ├── data/
    │   ├── preprocessing/
    │   ├── features/
    │   ├── models/
    │   ├── evaluation/
    │   ├── explainability/
    │   ├── visualization/
    │   └── inference/
    │
    ├── notebooks/
    │
    ├── models/
    │   ├── candidates/
    │   ├── best_model/
    │   └── exported/
    │
    ├── experiments/
    │
    ├── figures/
    │
    ├── predictions/
    │
    ├── reports/
    │
    └── logs/
```

The exact structure may be adapted to the dataset.

---

# 59. Final Quality Gate

The agent MUST NOT declare the project complete until it has checked the following.

## Dataset

- [ ] Dataset inspected
- [ ] Dataset structure documented
- [ ] Missing values analyzed
- [ ] Duplicates analyzed
- [ ] Outliers analyzed
- [ ] Target distribution analyzed
- [ ] Potential leakage investigated

## Preprocessing

- [ ] Train/test strategy defined
- [ ] Preprocessing pipeline created
- [ ] Leakage prevention verified
- [ ] Feature engineering completed
- [ ] Feature selection evaluated

## Models

- [ ] Baseline trained
- [ ] Classical ML models trained
- [ ] SVM evaluated where appropriate
- [ ] Random Forest evaluated
- [ ] Gradient boosting evaluated
- [ ] XGBoost evaluated where appropriate
- [ ] LightGBM evaluated where appropriate
- [ ] CatBoost evaluated where appropriate
- [ ] Best candidates tuned

## Evaluation

- [ ] Cross-validation completed
- [ ] Multiple metrics calculated
- [ ] Confusion matrix generated where applicable
- [ ] ROC analysis completed where applicable
- [ ] PR analysis completed where applicable
- [ ] Calibration evaluated where applicable
- [ ] Threshold analysis completed where applicable
- [ ] Error analysis completed
- [ ] Confidence analysis completed
- [ ] Statistical uncertainty evaluated where appropriate

## Explainability

- [ ] Feature importance
- [ ] Permutation importance
- [ ] SHAP where appropriate
- [ ] Individual prediction explanations where useful

## Figures

- [ ] Dataset figures
- [ ] Distribution figures
- [ ] Correlation figures
- [ ] Model comparison figures
- [ ] Evaluation figures
- [ ] Error-analysis figures
- [ ] Explainability figures
- [ ] Dimensionality-reduction figures where useful

## Final Model

- [ ] Best model selected
- [ ] Final pipeline trained
- [ ] Final test evaluation completed
- [ ] Model exported
- [ ] Metadata saved
- [ ] Inference script created
- [ ] Inference tested

## Documentation

- [ ] README updated
- [ ] Dataset report created
- [ ] Experiment log created
- [ ] Model comparison created
- [ ] Final report created
- [ ] Requirements recorded
- [ ] Reproducibility information recorded

---

# 60. Agent Completion Rule

The workflow is complete only after:

```text
Dataset Discovery
        ↓
Dataset Audit
        ↓
EDA
        ↓
Leakage Analysis
        ↓
Train/Validation/Test Strategy
        ↓
Preprocessing
        ↓
Feature Engineering
        ↓
Feature Selection
        ↓
Baseline Models
        ↓
Model Benchmark
        ↓
Hyperparameter Optimization
        ↓
Cross-Validation
        ↓
Class-Balance Analysis
        ↓
Model Comparison
        ↓
Error Analysis
        ↓
Explainability
        ↓
Final Evaluation
        ↓
Computational Benchmark
        ↓
Final Model
        ↓
Model Export
        ↓
Inference Testing
        ↓
Figures
        ↓
Experiment Logs
        ↓
Documentation
        ↓
Final Report
```

The agent must explicitly verify each stage before declaring success.

---

# 61. Final Agent Response

When finished, provide a concise but complete summary:

```text
Dataset:
Task:

Samples:
Features:

Best Model:
Best CV Score:
Final Test Score:

Key Metrics:
- Accuracy:
- Balanced Accuracy:
- Precision:
- Recall:
- F1:
- ROC-AUC:
- PR-AUC:
- MCC:

Training Time:
Inference Time:
Model Size:

Top Features:

Main Errors:

Generated Figures:
Generated Reports:

Model Location:
Inference Command:

Remaining Limitations:
Recommended Next Step:
```

The agent must clearly distinguish:

```text
Cross-validation performance
Validation performance
Final test performance
```

Never present one as another.

---

# 62. Practical Agent Behavior

The skill should work when the user starts an agent inside a folder containing only the dataset.

The user should not need to manually create:

- Project folders
- Scripts
- Notebooks
- Evaluation code
- Visualization code
- Model directories
- Reports
- Experiment logs

The agent is responsible for creating them.

The expected interaction is:

```text
User:
"Apply the machine learning skill to this dataset."

Agent:
1. Inspects dataset.
2. Determines task.
3. Creates ml_project/.
4. Runs complete pipeline.
5. Benchmarks appropriate models.
6. Tunes promising models.
7. Performs full evaluation.
8. Generates all relevant figures.
9. Performs explainability.
10. Exports best model.
11. Tests inference.
12. Writes final report.
13. Reports final metrics and artifacts.
```

Do not repeatedly ask the user for permission to perform ordinary ML workflow steps.

Ask only when a genuinely ambiguous decision cannot be resolved safely from the dataset or project context.

---

# 63. Non-Negotiable Rules

1. Never modify the original dataset.
2. Never delete user data.
3. Never leak information between train and test.
4. Never tune against the test set.
5. Never fabricate metrics.
6. Never claim an accuracy that was not measured.
7. Never optimize only for accuracy when it is inappropriate.
8. Never stop after training one model.
9. Never omit relevant evaluation merely because one metric looks good.
10. Never generate misleading figures.
11. Never claim clinical validity from ordinary ML metrics.
12. Always save the best reproducible pipeline.
13. Always preserve experiment history.
14. Always generate a final report.
15. Always verify the final inference pipeline.
16. Always distinguish CV, validation, and test performance.
17. Adapt the workflow to the dataset rather than blindly executing irrelevant algorithms.
18. Prefer scientifically valid performance over artificially high performance.
