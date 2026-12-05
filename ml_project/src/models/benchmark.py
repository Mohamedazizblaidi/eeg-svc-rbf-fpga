"""Model benchmark: all model families x feature sets, 5-fold StratifiedGroupKFold on TRAIN.

All preprocessing (scaling, feature selection) is INSIDE the CV pipeline => no leakage.
Test subjects are not touched anywhere in this script.
"""
import os, sys, json, time, warnings
import numpy as np, pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis, QuadraticDiscriminantAnalysis
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (RandomForestClassifier, ExtraTreesClassifier, GradientBoostingClassifier,
    HistGradientBoostingClassifier, AdaBoostClassifier)
from sklearn.calibration import CalibratedClassifierCV
from sklearn.svm import LinearSVC, SVC
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
warnings.filterwarnings('ignore')

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
from evaluation.metrics import compute_metrics
D=os.path.join(ROOT,'ml_project','data','interim')
E=os.path.join(ROOT,'ml_project','experiments')
F=os.path.join(ROOT,'ml_project','figures','models')
T=os.path.join(ROOT,'ml_project','reports','tables')
for p in (E,F,T): os.makedirs(p,exist_ok=True)
SEED=42

S=pd.read_csv(os.path.join(D,'subject_features.csv'),dtype={'ID':str,'Class':str})
meta=json.load(open(os.path.join(D,'subject_feature_metadata.json'),encoding='utf-8'))
fs=meta['feature_groups']
train_ids=set(pd.read_csv(os.path.join(ROOT,'ml_project','data','splits','train_subjects.csv'),dtype=str)['ID'])
S=S[S['ID'].isin(train_ids)].reset_index(drop=True)   # TRAIN ONLY
y=(S['Class']=='ADHD').astype(int).to_numpy()
groups=S['ID'].to_numpy()
print('Benchmark train subjects:',len(S),'class counts:',np.bincount(y),flush=True)

def models():
    return {
      'Dummy_stratified': DummyClassifier(strategy='stratified',random_state=SEED),
      'LogReg_L2': LogisticRegression(C=1.0,max_iter=5000),
      'LogReg_L1': LogisticRegression(penalty='l1',solver='liblinear',C=0.5,max_iter=5000),
      'LDA': LinearDiscriminantAnalysis(solver='lsqr',shrinkage='auto'),
      'QDA': QuadraticDiscriminantAnalysis(reg_param=0.1),
      'GaussianNB': GaussianNB(),
      'KNN_5': KNeighborsClassifier(n_neighbors=5),
      'DecisionTree': DecisionTreeClassifier(max_depth=4,min_samples_leaf=3,random_state=SEED),
      'RandomForest': RandomForestClassifier(n_estimators=300,min_samples_leaf=2,n_jobs=2,random_state=SEED),
      'ExtraTrees': ExtraTreesClassifier(n_estimators=300,min_samples_leaf=2,n_jobs=2,random_state=SEED),
      'GradientBoosting': GradientBoostingClassifier(n_estimators=150,max_depth=2,learning_rate=0.05,random_state=SEED),
      'HistGradientBoosting': HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=7,learning_rate=0.06,random_state=SEED),
      'AdaBoost': AdaBoostClassifier(n_estimators=150,learning_rate=0.05,random_state=SEED),
      'LinearSVC': CalibratedClassifierCV(LinearSVC(C=0.1),cv=3),
      'SVC_RBF': SVC(kernel='rbf',C=1.0,gamma='scale',probability=True,random_state=SEED),
      'SVC_poly': SVC(kernel='poly',degree=2,C=1.0,probability=True,random_state=SEED),
      'XGBoost': XGBClassifier(n_estimators=250,max_depth=2,learning_rate=0.05,subsample=0.8,
            colsample_bytree=0.7,reg_lambda=2,eval_metric='logloss',n_jobs=2,random_state=SEED),
      'LightGBM': LGBMClassifier(n_estimators=250,num_leaves=7,learning_rate=0.05,
            min_child_samples=5,reg_lambda=2,n_jobs=2,verbose=-1,random_state=SEED),
      'CatBoost': CatBoostClassifier(iterations=250,depth=3,learning_rate=0.05,
            l2_leaf_reg=3,verbose=0,thread_count=2,random_seed=SEED),
    }

def pipeline(est, fset):
    steps=[('scale',StandardScaler())]
    if fset=='rich':
        steps.append(('select',SelectKBest(f_classif,k=60)))
    steps.append(('model',est))
    return Pipeline(steps)

def proba(est,X):
    if hasattr(est,'predict_proba'):
        p=est.predict_proba(X)
        return p[:,list(est.classes_).index(1)]
    d=est.decision_function(X)
    return 1/(1+np.exp(-d))

cv=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED)
rows=[]; oof_store={}
t_start=time.time()
for fset in ['primary','compact','rich']:
    X=S[fs[fset]].to_numpy()
    for mname,maker in models().items():
        t0=time.time()
        try:
            pipe=pipeline(maker,fset)
            oof=np.zeros(len(y))
            for tr,va in cv.split(X,y,groups):
                pipe.fit(X[tr],y[tr])
                oof[va]=proba(pipe,X[va])
            mt=compute_metrics(y,oof)
            rows.append({'model':mname,'feature_set':fset,'n_features':X.shape[1],
                         **{k:v for k,v in mt.items()},
                         'fit_seconds':time.time()-t0})
            oof_store[f'{mname}|{fset}']=oof
            print(f'{fset:8s} {mname:22s} bacc={mt["balanced_accuracy"]:.3f} auc={mt["roc_auc"]:.3f} '
                  f'({time.time()-t0:.1f}s)',flush=True)
        except Exception as e:
            rows.append({'model':mname,'feature_set':fset,'n_features':X.shape[1],
                         'error':f'{type(e).__name__}: {e}'})
            print(f'FAILED {fset} {mname}: {e}',flush=True)

res=pd.DataFrame(rows)
res.to_csv(os.path.join(E,'benchmark_results.csv'),index=False)
np.savez_compressed(os.path.join(E,'benchmark_oof_predictions.npz'),**oof_store,
                    y=y,ids=groups)
log=pd.DataFrame([{
 'experiment_id':f'bench_{i:03d}','timestamp':'2026-11-22','stage':'benchmark',
 'model':r.get('model'),'features':r.get('feature_set'),'preprocessing':'StandardScaler(+SelectKBest60 for rich)',
 'hyperparameters':'defaults','cv_score':r.get('balanced_accuracy'),'validation_score':None,
 'test_score':None,'training_time':r.get('fit_seconds'),
 'notes':r.get('error','')} for i,r in res.iterrows()])
log.to_csv(os.path.join(E,'experiment_log.csv'),index=False)
print('TOTAL seconds',round(time.time()-t_start,1),flush=True)
print(res[['model','feature_set','balanced_accuracy','roc_auc','f1']].sort_values(
      'balanced_accuracy',ascending=False).head(12).to_string(index=False))
