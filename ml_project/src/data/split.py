"""Subject-level stratified 70/15/15 split. Test IDs are frozen and never used for selection."""
import os, json
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..','..','..'))
IN = os.path.join(ROOT,'ml_project','data','interim','subject_features.csv')
OUT = os.path.join(ROOT,'ml_project','data','splits')
os.makedirs(OUT, exist_ok=True)
SEED=42

S = pd.read_csv(IN, dtype={'ID':str,'Class':str})
sub = S[['ID','Class']].copy()

# train 70 / val 15 / test 15 -- all at SUBJECT level
idx = np.arange(len(sub))
tr_idx, tmp_idx = train_test_split(idx, test_size=0.30, stratify=sub['Class'], random_state=SEED)
va_idx, te_idx = train_test_split(tmp_idx, test_size=0.50, stratify=sub['Class'].iloc[tmp_idx], random_state=SEED)

for name, ids in [('train',tr_idx),('validation',va_idx),('test',te_idx)]:
    sub.iloc[ids].to_csv(os.path.join(OUT,f'{name}_subjects.csv'),index=False)

manifest = {
    'seed': SEED,
    'strategy': 'subject-level stratified 70/15/15 (each ID appears in exactly one split)',
    'grouping': 'ID (also used as groups in StratifiedGroupKFold)',
    'counts': {k:int(len(v)) for k,v in [('train',tr_idx),('validation',va_idx),('test',te_idx)]},
    'class_counts': {},
    'test_ids': sorted(sub['ID'].iloc[te_idx].tolist()),
    'notes': 'Test IDs frozen before any model fitting. Never used for selection or tuning.'
}
for name, ids in [('train',tr_idx),('validation',va_idx),('test',te_idx)]:
    manifest['class_counts'][name] = {str(k):int(v) for k,v in sub['Class'].iloc[ids].value_counts().items()}

with open(os.path.join(OUT,'split_manifest.json'),'w',encoding='utf-8') as fh:
    json.dump(manifest,fh,indent=2)
print(json.dumps(manifest,indent=2))
