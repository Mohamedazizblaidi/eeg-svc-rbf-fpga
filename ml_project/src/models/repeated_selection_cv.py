"""Repeated grouped CV on train+validation (103 subjects) for stable final-model selection.
Test set remains untouched. Uses tuned hyperparameters from nested CV stage."""
import os, sys, json, ast, time, warnings
import numpy as np, pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.model_selection import StratifiedGroupKFold, RepeatedStratifiedKFold, cross_val_predict
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
from evaluation.metrics import compute_metrics
D=os.path.join(ROOT,'ml_project','data','interim'); E=os.path.join(ROOT,'ml_project','experiments')
T=os.path.join(ROOT,'ml_project','reports','tables')
SEED=42
S=pd.read_csv(os.path.join(D,'subject_features.csv'),dtype={'ID':str,'Class':str})
meta=json.load(open(os.path.join(D,'subject_feature_metadata.json'),encoding='utf-8'))
fs=meta['feature_groups']
sp=os.path.join(ROOT,'ml_project','data','splits')
keep_ids=set(pd.read_csv(os.path.join(sp,'train_subjects.csv'),dtype=str)['ID']) | \
         set(pd.read_csv(os.path.join(sp,'validation_subjects.csv'),dtype=str)['ID'])
S=S[S.ID.isin(keep_ids)].reset_index(drop=True)
y=(S['Class']=='ADHD').astype(int).to_numpy(); g=S['ID'].to_numpy()

tun=pd.read_csv(os.path.join(E,'tuning_results.csv')).set_index('candidate')
def cast(v):
    if isinstance(v,str):
        if v=='None': return None
        try: return float(v) if '.' in v else int(v)
        except ValueError: return v
    return v
def params(cand):
    return {k:cast(v) for k,v in ast.literal_eval(tun.loc[cand,'best_params_full_train']).items()}
def base(fset,est):
    st=[('scale',StandardScaler())]
    if fset=='rich': st.append(('select',SelectKBest(f_classif,k=60)))
    st.append(('model',est)); return Pipeline(st)

SPECS={
 'LogReg_L2|rich': lambda: Pipeline([('scale',StandardScaler()),('select',SelectKBest(f_classif,k=60)),('model',LogisticRegression(max_iter=5000))]),
 'LogReg_L1|compact': lambda: Pipeline([('scale',StandardScaler()),('model',LogisticRegression(penalty='l1',solver='liblinear',max_iter=5000))]),
 'SVC_RBF|rich': lambda: Pipeline([('scale',StandardScaler()),('select',SelectKBest(f_classif,k=60)),('model',SVC(kernel='rbf',probability=True,random_state=SEED))]),
 'RandomForest|rich': lambda: Pipeline([('scale',StandardScaler()),('select',SelectKBest(f_classif,k=60)),('model',RandomForestClassifier(n_estimators=300,n_jobs=2,random_state=SEED))]),
 'XGBoost|primary': lambda: Pipeline([('scale',StandardScaler()),('model',XGBClassifier(n_estimators=200,eval_metric='logloss',n_jobs=2,random_state=SEED))]),
}
rows=[]; store={}
t0=time.time()
for cand,maker in SPECS.items():
    name,fset=cand.split('|'); X=S[fs[fset]].to_numpy()
    pipe=maker(); pipe.set_params(**params(cand))
    # RepeatedStratifiedKFold would ignore groups; use StratifiedGroupKFold with 5 repeats via manual loop
    probs=np.zeros((5,len(y)))
    for r in range(5):
        cv=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED+100+r)
        probs[r]=cross_val_predict(pipe,X,y,groups=g,cv=cv,method='predict_proba',n_jobs=1)[:,1]
    mets=[compute_metrics(y,pr) for pr in probs]
    bacc=np.array([m['balanced_accuracy'] for m in mets]); auc=np.array([m['roc_auc'] for m in mets])
    rows.append({'candidate':cand,'mean_bacc':bacc.mean(),'sd_bacc':bacc.std(),
                 'mean_auc':auc.mean(),'sd_auc':auc.std(),
                 'min_bacc':bacc.min(),'max_bacc':bacc.max(),
                 'mean_f1':np.mean([m['f1'] for m in mets]),
                 'mean_log_loss':np.mean([m['log_loss'] for m in mets])})
    store[cand]=probs
    print(f'{cand:22s} bacc={bacc.mean():.3f}+/-{bacc.std():.3f} auc={auc.mean():.3f}+/-{auc.std():.3f}',flush=True)
res=pd.DataFrame(rows).sort_values('mean_bacc',ascending=False)
res.to_csv(os.path.join(T,'repeated_selection_cv.csv'),index=False)
np.savez_compressed(os.path.join(E,'repeated_selection_predictions.npz'),y=y,**store)
log=pd.read_csv(os.path.join(E,'experiment_log.csv'))
extra=pd.DataFrame([{'experiment_id':f'sel_{i:03d}','timestamp':'2026-11-22','stage':'selection_cv',
 'model':r['candidate'].split('|')[0],'features':r['candidate'].split('|')[1],
 'preprocessing':'pipeline-internal','hyperparameters':'tuned','cv_score':r['mean_bacc'],
 'validation_score':None,'test_score':None,'training_time':None,
 'notes':'5x5 repeated StratifiedGroupKFold on train+validation (102 subjects)'} for i,r in res.iterrows()])
pd.concat([log,extra],ignore_index=True).to_csv(os.path.join(E,'experiment_log.csv'),index=False)
print('TOTAL',round(time.time()-t0,1),'s',flush=True)
print(res.to_string(index=False))
