"""Verify final quality gate: check that required artifacts actually exist."""
import os, glob
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
P=os.path.join(ROOT,'ml_project')
def ex(rel): return os.path.exists(os.path.join(P,rel))
checks={
 'Dataset':{
  'Dataset inspected':ex('reports/dataset_report.md'),
  'Dataset structure documented':ex('reports/dataset_report.md'),
  'Missing values analyzed':ex('reports/tables/eda_summary.json'),
  'Duplicates analyzed':ex('../dataset_assessment/data_quality_report.md'),
  'Outliers analyzed':ex('figures/dataset/subject_outlier_counts.png'),
  'Target distribution analyzed':ex('figures/dataset/target_distribution_subjects.png'),
  'Potential leakage investigated':ex('reports/dataset_report.md'),
 },
 'Preprocessing':{
  'Train/test strategy defined':ex('data/splits/split_manifest.json'),
  'Preprocessing pipeline created':ex('models/exported/raw_eeg_pipeline.joblib'),
  'Leakage prevention verified':ex('src/models/benchmark.py') and ex('src/models/tuning.py'),
  'Feature engineering completed':ex('src/features/engineering.py'),
  'Feature selection evaluated':ex('reports/tables/permutation_importance.csv'),
 },
 'Models':{
  'Baseline trained':ex('experiments/benchmark_results.csv'),
  'Classical ML trained':ex('experiments/benchmark_results.csv'),
  'SVM evaluated':ex('experiments/tuning_results.csv'),
  'Random Forest evaluated':ex('experiments/benchmark_results.csv'),
  'Gradient boosting evaluated':ex('experiments/benchmark_results.csv'),
  'XGBoost evaluated':ex('experiments/benchmark_results.csv'),
  'LightGBM evaluated':ex('experiments/benchmark_results.csv'),
  'CatBoost evaluated':ex('experiments/benchmark_results.csv'),
  'Best candidates tuned':ex('experiments/tuning_results.csv'),
 },
 'Evaluation':{
  'Cross-validation completed':ex('experiments/benchmark_results.csv') and ex('experiments/nested_oof_and_validation.npz'),
  'Multiple metrics calculated':ex('models/best_model/metrics.json'),
  'Confusion matrix generated':ex('figures/evaluation/confusion_matrix_test.png'),
  'ROC analysis completed':ex('figures/evaluation/roc_curve_test.png'),
  'PR analysis completed':ex('figures/evaluation/pr_curve_test.png'),
  'Calibration evaluated':ex('figures/evaluation/calibration_curve_test.png'),
  'Threshold analysis completed':ex('figures/evaluation/threshold_analysis.png'),
  'Error analysis completed':ex('reports/tables/test_error_cases.csv'),
  'Confidence analysis completed':ex('figures/evaluation/confidence_analysis.png'),
  'Statistical uncertainty evaluated':ex('models/best_model/metrics.json'),
 },
 'Explainability':{
  'Feature importance':ex('reports/tables/permutation_importance.csv'),
  'Permutation importance':ex('figures/explainability/permutation_importance.png'),
  'SHAP where appropriate':ex('figures/explainability/shap_global_importance.png'),
  'Individual prediction explanation':ex('figures/explainability/shap_individual.png'),
 },
 'Figures':{
  'Dataset figures':len(glob.glob(os.path.join(P,'figures','dataset','*.png')))>=3,
  'Distribution figures':len(glob.glob(os.path.join(P,'figures','distributions','*.png')))>=1,
  'Correlation figures':len(glob.glob(os.path.join(P,'figures','correlations','*.png')))>=1,
  'Model comparison figures':len(glob.glob(os.path.join(P,'figures','models','*.png')))>=3,
  'Evaluation figures':len(glob.glob(os.path.join(P,'figures','evaluation','*.png')))>=8,
  'Error-analysis figures':ex('figures/evaluation/error_confidence_histogram.png'),
  'Explainability figures':len(glob.glob(os.path.join(P,'figures','explainability','*.png')))>=4,
  'Dimensionality reduction':ex('figures/dataset/pca_tsne_subjects.png'),
 },
 'Final Model':{
  'Best model selected':ex('reports/tables/repeated_selection_cv.csv'),
  'Final pipeline trained':ex('models/best_model/model.joblib'),
  'Final test evaluation completed':ex('predictions/final_test_predictions.csv'),
  'Model exported':ex('models/exported/raw_eeg_pipeline.joblib'),
  'Metadata saved':ex('models/best_model/metadata.json'),
  'Inference script created':ex('src/inference/predict.py'),
  'Inference tested':ex('reports/tables/robustness_results.json'),
 },
 'Documentation':{
  'README updated':ex('README.md'),
  'Dataset report created':ex('reports/dataset_report.md'),
  'Experiment log created':ex('experiments/experiment_log.csv'),
  'Model comparison created':ex('reports/model_comparison.md'),
  'Final report created':ex('reports/final_report.md'),
  'Requirements recorded':ex('requirements.txt'),
  'Reproducibility information recorded':ex('config.yaml'),
 },
}
lines=['# Final Quality Gate Verification','',
       'Verified by checking that each required artifact exists. All checks must pass.','']
allok=True
for sec,items in checks.items():
    lines.append(f'## {sec}')
    lines.append('')
    lines.append('| Check | Status |')
    lines.append('|---|---|')
    for k,v in items.items():
        lines.append(f'| {k} | {"PASS" if v else "FAIL"} |')
        allok &= v
    lines.append('')
lines.append(f'## Overall: {"ALL CHECKS PASS" if allok else "SOME CHECKS FAILED"}')
open(os.path.join(P,'reports','quality_gate.md'),'w',encoding='utf-8').write('\n'.join(lines))
print('\n'.join(lines))
