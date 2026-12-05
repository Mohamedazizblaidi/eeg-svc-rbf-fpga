"""Robustness probes on a held-out test subject (no model changes, no refitting)."""
import os, sys, json, numpy as np, pandas as pd, joblib
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
sysd=ROOT+r'\ml_project\data\interim\inference_sample_raw_eeg.csv'
raw=pd.read_csv(sysd)
model=joblib.load(ROOT+r'\ml_project\models\exported\raw_eeg_pipeline.joblib')
base=float(model.predict_proba(raw)[:,1][0])
rng=np.random.default_rng(42)
res={'baseline_p_ADHD':base}

# jitter
for scale in [0.005,0.02,0.05]:
    x=raw.copy()+rng.normal(0,scale*raw.std().mean(),size=raw.shape)
    res[f'jitter_{scale}_p']=float(model.predict_proba(x)[:,1][0])
# scaling (gain change)
for g in [0.9,1.1]:
    res[f'gain_{g}_p']=float(model.predict_proba(raw*g)[:,1][0])
# extreme outlier injection
x=raw.copy(); x.iloc[0:5,:]=50000.0
res['extreme_outlier_p']=float(model.predict_proba(x)[:,1][0])
# duplicate rows
x=pd.concat([raw,raw.iloc[:100]],ignore_index=True)
res['duplicated_100_rows_p']=float(model.predict_proba(x)[:,1][0])
# single-channel drop (set to zero) for 3 channels
for ch in ['Fp1','Cz','P7']:
    x=raw.copy(); x[ch]=0.0
    res[f'zero_{ch}_p']=float(model.predict_proba(x)[:,1][0])
# invalid input handling
try:
    model.predict_proba(raw.iloc[:,:3])
    res['invalid_input']='NOT DETECTED'
except Exception as e:
    res['invalid_input']=f'rejected: {type(e).__name__}'

json.dump(res,open(ROOT+r'\ml_project\reports\tables\robustness_results.json','w'),indent=2)
print(json.dumps(res,indent=2))
