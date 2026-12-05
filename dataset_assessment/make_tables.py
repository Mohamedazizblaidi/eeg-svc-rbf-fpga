"""Build assessment tables from observation, plus the scorecard and blocker register."""
import os, json, numpy as np, pandas as pd

OUT=os.path.dirname(os.path.abspath(__file__))
T=os.path.join(OUT,'tables')
p1=json.load(open(os.path.join(OUT,'profile_full.json'),encoding='utf-8'))
p2=json.load(open(os.path.join(OUT,'profile_pass2.json'),encoding='utf-8'))
p3=json.load(open(os.path.join(OUT,'profile_pass3.json'),encoding='utf-8'))
p5=json.load(open(os.path.join(OUT,'profile_pass5.json'),encoding='utf-8'))

# feature summary
rows=[]
for c,s in p1['numeric'].items():
    rows.append({'feature':c,'dtype':'float32','n_numeric':s['n'],
        'n_unique':s['n_unique'],'missing':p1['missing_per_col'][c],
        'min':s['min'],'q01':s['q01'],'median':s['median'],'mean':s['mean'],
        'q99':s['q99'],'max':s['max'],'std':s['std'],'skew':s['skew'],
        'kurtosis':s['kurtosis'],'pct_integer_valued':s['pct_integer_valued'],
        'n_negative':s['n_negative'],'n_zero':s['n_zero'],
        'subject_icc1':p3['icc1_by_feature'][c],
        'subject_lag1_cohens_d':p5['lag1_cohens_d_all_channels'][c],
        'subject_std_cohens_d':p5['std_cohens_d_all_channels'][c]})
pd.DataFrame(rows).to_csv(os.path.join(T,'feature_summary.csv'),index=False)

# class distribution
cd=[]
for cls,n in p1['class_counts'].items():
    cd.append({'level':'row','class':cls,'count':n,'pct':p1['class_pct'][cls]})
for cls,n in p2['subject_class_counts'].items():
    cd.append({'level':'subject','class':cls,'count':n,'pct':round(100*n/121,2)})
pd.DataFrame(cd).to_csv(os.path.join(T,'class_distribution.csv'),index=False)

# readiness scorecard
score=[
 ('Data quality',8,'Low','No missing values; 45 exact duplicate rows; 18 rows with extreme values; quantized grid.'),
 ('Sample size (rows)',9,'Low','2,166,383 rows; abundant for row-level but misleading.'),
 ('Sample size (independent subjects)',4,'High','Only 121 subjects (61 ADHD / 60 Control); ~6.4 subjects/feature.'),
 ('Label quality',6,'Medium','Class consistent per subject; diagnosis criteria, source, rater, confidence undocumented.'),
 ('Feature quality',3,'High','19 quantized integer-valued channels; units, band, sampling rate, preprocessing all unknown.'),
 ('Independence',2,'Critical','Strong within-subject autocorrelation (lag-1 0.6–0.97); rows are time points, not independent units.'),
 ('Leakage risk',2,'Critical','Subject leakage under random row split; ID number encodes cohort; acquisition confound unmeasured.'),
 ('Class balance',8,'Low','Near-balanced at subject level (61/60); 55.7/44.3 at row level due to unequal recording lengths.'),
 ('Representativeness',2,'Critical','No demographics, site, device, age, sex, severity, or collection period metadata.'),
 ('Metadata',1,'Critical','No data dictionary, README, units, protocol, or external documentation supplied.'),
 ('Evaluation feasibility',4,'High','Grouped subject-level CV possible but only 121 groups; no external validation cohort.'),
 ('Generalization potential',3,'High','Single undocumented source; acquisition confound cannot be excluded.'),
]
sc=pd.DataFrame(score,columns=['Dimension','Score_out_of_10','Risk','Evidence'])
sc.to_csv(os.path.join(T,'readiness_scorecard.csv'),index=False)
print('Mean score (diagnostic only):',round(sc.Score_out_of_10.mean(),2))

# blockers
blockers=[
 (1,'Unusable target semantics / independence','Critical',
  'Class is subject-level but repeated on 2.16M time-point rows; lag-1 autocorrelation 0.6-0.97.',
  'Random row split leaks subject and inflates performance; row-level prediction is not a valid clinical task.'),
 (2,'No metadata or data dictionary','Critical',
  'Units, band, sampling rate, montage reference, preprocessing, collection period, demographics all absent.',
  'Cannot interpret features, validate measurements, or assess representativeness/confounds.'),
 (3,'ID encodes cohort/class','High',
  'ID numbers 1-25 all ADHD; 51-150 nearly all Control; 176-275 mostly ADHD; 301+ all Control.',
  'ID used as feature would produce spurious performance; must be dropped and group splitting enforced.'),
 (4,'Acquisition confound cannot be excluded','High',
  'Subject-level variance d≈-0.51 and lag-1 d≈+0.55 across nearly all channels; no site/device metadata.',
  'Signal may reflect recording/filtering differences rather than ADHD physiology.'),
 (5,'Small independent sample','High',
  '121 subjects for 19+ engineered features (~6.4/feature); no external cohort.',
  'Overfitting, unstable feature selection, wide confidence intervals, no external validation.'),
 (6,'Extreme outliers / quantization','Medium',
  'Max values up to 13,813 vs p99 ≈ 965; 89% of value-grid steps ≈ 35; 18 rows with |value|>5000.',
  'Scale/artifacts may distort distance-based or tree-based learners; needs domain validation.'),
 (7,'Unequal rows per subject','Medium',
  'ADHD median 18,389 rows vs Control 15,629; max 43,252 vs 25,985.',
  'Row-level weighting over-represents some ADHD subjects; class prevalence is not population prevalence.'),
 (8,'No external validation set','Medium',
  'Single source, no site/device variation documented.',
  'Cannot establish transportability or clinical relevance.'),
]
pd.DataFrame(blockers,columns=['rank','blocker','severity','evidence','why_it_matters']).to_csv(
    os.path.join(T,'critical_blockers.csv'),index=False)

# remediation
rem=[
 ('Obtain documentation / data dictionary','Must fix before ML','Critical',
  'No units/protocol metadata observed','Interpretability and confound assessment impossible',
  'Fetch dataset documentation, paper, and collection protocol; record units, band, sampling rate, reference.',
  'Enables defensible feature engineering','No'),
 ('Re-frame to subject-level task','Must fix before ML','Critical',
  'Label is subject-level; rows autocorrelated','Prevents invalid row-level claims',
  'Aggregate each subject to temporal/spectral features; treat 121 subjects as the sample.',
  'Scientifically valid target semantics','No'),
 ('Enforce grouped validation','Must fix before ML','Critical',
  '121 subjects, repeated rows','Prevents subject leakage',
  'Use StratifiedGroupKFold on ID (or GroupShuffleSplit holdout); never plain random row split.',
  'Trustworthy performance estimate','No'),
 ('Drop ID from features','Must fix before ML','High',
  'ID number ranges align with class','Avoids metadata leakage',
  'Exclude ID; use it only as grouping key.','Removes spurious signal','No'),
 ('Investigate acquisition confound','Must fix before ML','High',
  'Variance/autocorrelation differences on all channels','Physiology vs artifact unresolved',
  'Compare site/device/protocol metadata; run sensitivity analyses; seek external cohort.',
  'Valid scientific interpretation','Yes'),
 ('Handle outliers and verify scale','Strongly recommended','Medium',
  'Extreme values up to 13,813','Robustness of estimates',
  'Winsorize or robust-scale after domain confirmation; document rule.','More stable estimates','No'),
 ('Balance subject weights','Strongly recommended','Medium',
  'Unequal rows per subject','Avoid weighting bias',
  'Use one row per subject (aggregate) or inverse-subject-size weights.','Unbiased subject-level estimate','No'),
 ('Add external validation cohort','Strongly recommended','High',
  'No external data','Generalization unknown',
  'Acquire an independent ADHD/control EEG cohort with documented protocol.','Establishes transportability','Yes'),
 ('Collect demographics and clinical metadata','Strongly recommended','High',
  'No age/sex/severity','Cannot assess representativeness or adjust for confounds',
  'Obtain age, sex, medication, severity, comorbidity, site.','Supports subgroup and bias analysis','Yes'),
 ('Feature selection / regularization','Optional','Medium',
  '121 subjects vs 19+ derived features','Overfitting risk',
  'Use L1/elastic-net or PCA within CV folds only.','Variance reduction','No'),
]
pd.DataFrame(rem,columns=['action','priority','severity','problem','why_it_matters','recommended_action',
                          'expected_impact','requires_new_data']).to_csv(
    os.path.join(T,'remediation_plan.csv'),index=False)
print('Tables complete in',T)
