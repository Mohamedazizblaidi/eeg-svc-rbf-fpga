"""Standalone inference: raw EEG rows for ONE subject -> ADHD probability.

Usage:
  python src/inference/predict.py --input sample_raw_eeg.csv
  python src/inference/predict.py --input subject_features.csv --mode features
Outputs JSON with predicted class and P(ADHD).
"""
import argparse, json, os, sys
import numpy as np, pandas as pd, joblib

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
from features.engineering import COLS

RAW_MODEL=os.path.join(ROOT,'ml_project','models','exported','raw_eeg_pipeline.joblib')
FEAT_MODEL=os.path.join(ROOT,'ml_project','models','exported','subject_feature_pipeline.joblib')
META=os.path.join(ROOT,'ml_project','models','best_model','feature_names.json')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',required=True)
    ap.add_argument('--mode',choices=['raw','features'],default='raw')
    ap.add_argument('--output',default=None)
    a=ap.parse_args()
    try:
        df=pd.read_csv(a.input)
        if a.mode=='raw':
            missing=[c for c in COLS if c not in df.columns]
            if missing: raise ValueError(f'missing EEG channels: {missing}')
            if len(df)<64: raise ValueError('need at least 64 samples for Welch PSD')
            raw=df[COLS].apply(pd.to_numeric,errors='coerce')
            if raw.isna().any().any(): raise ValueError('non-numeric values in EEG channels')
            model=joblib.load(RAW_MODEL)
            p=float(model.predict_proba(raw)[:,1][0])
        else:
            names=json.load(open(META))['feature_names']
            missing=[c for c in names if c not in df.columns]
            if missing: raise ValueError(f'missing subject features ({len(missing)}): {missing[:5]}...')
            model=joblib.load(FEAT_MODEL)
            p=float(model.predict_proba(df[names])[:,1][0])
        out={'predicted_class':'ADHD' if p>=0.5 else 'Control',
             'p_ADHD':round(p,6),'p_Control':round(1-p,6),
             'threshold':0.5,'model':'SVC_RBF_subject_level',
             'note':'research use only; not a clinical device'}
        print(json.dumps(out,indent=2))
        if a.output:
            with open(a.output,'w') as fh: json.dump(out,fh,indent=2)
    except Exception as e:
        print(json.dumps({'error':f'{type(e).__name__}: {e}'},indent=2))
        sys.exit(1)

if __name__=='__main__': main()
