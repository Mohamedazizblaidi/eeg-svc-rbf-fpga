"""Nested grouped CV: tune inside each outer fold; evaluate on validation for final selection."""
import os, sys, json, time, warnings
import numpy as np, pandas as pd
from scipy.stats import loguniform
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.model_selection import StratifiedGroupKFold, RandomizedSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.svm import LinearSVC, SVC
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
warnings.filterwarnings('ignore')

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
from evaluation.metrics import compute_metrics
D=os.path.join(ROOT,'ml_project','data','interim'); E=os.path.join(ROOT,'ml_project','experiments')
T=os.path.join(ROOT,'ml_project','reports','tables')
for p in (E,T): os.makedirs(p,exist_ok=True)
SEED=42

S=pd.read_csv(os.path.join(D,'subject_features.csv'),dtype={'ID':str,'Class':str})
meta=json.load(open(os.path.join(D,'subject_feature_metadata.json'),encoding='utf-8'))
fs=meta['feature_groups']
splits=os.path.join(ROOT,'ml_project','data','splits')
tr_ids=set(pd.read_csv(os.path.join(splits,'train_subjects.csv'),dtype=str)['ID'])
va_ids=set(pd.read_csv(os.path.join(splits,'validation_subjects.csv'),dtype=str)['ID'])
tr=S[S.ID.isin(tr_ids)].reset_index(drop=True); va=S[S.ID.isin(va_ids)].reset_index(drop=True)
y=(tr['Class']=='ADHD').astype(int).to_numpy(); g=tr['ID'].to_numpy()
yva=(va['Class']=='ADHD').astype(int).to_numpy()

def base(fset,est):
    st=[('scale',StandardScaler())]
    if fset=='rich': st.append(('select',SelectKBest(f_classif,k=60)))
    st.append(('model',est)); return Pipeline(st)

CAND={
 'LogReg_L2|rich': (base('rich',LogisticRegression(max_iter=5000)),
    {'model__C':loguniform(0.01,100)}),
 'LogReg_L1|compact': (base('compact',LogisticRegression(penalty='l1',solver='liblinear',max_iter=5000)),
    {'model__C':loguniform(0.01,10)}),
 'LinearSVC|rich': (base('rich',CalibratedClassifierCV(LinearSVC(),cv=3)),
    {'model__estimator__C':loguniform(0.001,10)}),
 'SVC_RBF|rich': (base('rich',SVC(kernel='rbf',probability=True,random_state=SEED)),
    {'model__C':loguniform(0.1,100),'model__gamma':loguniform(1e-3,1.0)}),
 'RandomForest|rich': (base('rich',RandomForestClassifier(n_estimators=300,n_jobs=2,random_state=SEED)),
    {'model__max_depth':[None,3,5],'model__min_samples_leaf':[1,2,4],'model__max_features':['sqrt',0.5]}),
 'XGBoost|primary': (base('primary',XGBClassifier(n_estimators=200,eval_metric='logloss',n_jobs=2,random_state=SEED)),
    {'model__max_depth':[1,2,3],'model__learning_rate':[0.01,0.05,0.1],
     'model__subsample':[0.7,0.9],'model__colsample_bytree':[0.6,1.0],'model__reg_lambda':[1,5]}),
 'LightGBM|compact': (base('compact',LGBMClassifier(n_estimators=200,verbose=-1,n_jobs=2,random_state=SEED)),
    {'model__num_leaves':[3,7,15],'model__learning_rate':[0.01,0.05,0.1],
     'model__min_child_samples':[3,5,10],'model__reg_lambda':[1,5]}),
 'CatBoost|primary': (base('primary',CatBoostClassifier(iterations=200,verbose=0,thread_count=2,random_seed=SEED)),
    {'model__depth':[2,3,4],'model__learning_rate':[0.01,0.05,0.1],'model__l2_leaf_reg':[1,3,10]}),
}

outer=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED)
inner=StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=SEED)
rows=[]; oof_store={}; val_store={}; fold_params={}
t0all=time.time()
for key,(pipe0,grid) in CAND.items():
    name,fset=key.split('|'); X=tr[fs[fset]].to_numpy(); XV=va[fs[fset]].to_numpy()
    oof=np.zeros(len(y)); vp=np.zeros(len(yva)); t0=time.time(); fp=[]
    for oi,(it,iv) in enumerate(outer.split(X,y,g)):
        search=RandomizedSearchCV(pipe0,grid,n_iter=10,scoring='balanced_accuracy',
                                  cv=inner,n_jobs=-1,random_state=SEED+oi,refit=True,error_score='raise')
        search.fit(X[it],y[it],groups=g[it])
        best=search.best_estimator_
        oof[iv]=best.predict_proba(X[iv])[:,1]
        vp=best.predict_proba(XV)[:,1] if oi==0 else vp+0  # keep fold-0 only for val diagnostic
        fp.append({'fold':oi,'params':{k:str(v) for k,v in search.best_params_.items()},
                   'inner_cv_score':float(search.best_score_)})
    met=compute_metrics(y,oof)
    # full-train refit for validation evaluation (validation stays out of tuning)
    search=RandomizedSearchCV(pipe0,grid,n_iter=10,scoring='balanced_accuracy',cv=inner,
                              n_jobs=-1,random_state=SEED,refit=True)
    search.fit(X,y,groups=g)
    vp=search.best_estimator_.predict_proba(XV)[:,1]
    vmet=compute_metrics(yva,vp)
    rows.append({'candidate':key,'model':name,'feature_set':fset,'n_features':X.shape[1],
                 'nested_cv_balanced_accuracy':met['balanced_accuracy'],'nested_cv_roc_auc':met['roc_auc'],
                 'nested_cv_f1':met['f1'],'nested_cv_accuracy':met['accuracy'],
                 'nested_cv_log_loss':met['log_loss'],
                 'validation_balanced_accuracy':vmet['balanced_accuracy'],'validation_roc_auc':vmet['roc_auc'],
                 'validation_f1':vmet['f1'],'validation_accuracy':vmet['accuracy'],
                 'best_params_full_train':{k:str(v) for k,v in search.best_params_.items()},
                 'seconds':round(time.time()-t0,1)})
    oof_store[key]=oof; val_store[key]=vp; fold_params[key]=fp
    print(f'{key:24s} nested_bacc={met["balanced_accuracy"]:.3f} auc={met["roc_auc"]:.3f} '
          f'val_bacc={vmet["balanced_accuracy"]:.3f} val_auc={vmet["roc_auc"]:.3f} '
          f'({time.time()-t0:.1f}s)',flush=True)

res=pd.DataFrame(rows)
res.to_csv(os.path.join(E,'tuning_results.csv'),index=False)
res[['candidate','nested_cv_balanced_accuracy','nested_cv_roc_auc','validation_balanced_accuracy',
     'validation_roc_auc','seconds']].to_csv(os.path.join(T,'nested_cv_summary.csv'),index=False)
np.savez_compressed(os.path.join(E,'nested_oof_and_validation.npz'),y=y,yva=yva,
                    **{f'oof_{k}':v for k,v in oof_store.items()},
                    **{f'val_{k}':v for k,v in val_store.items()})
json.dump(fold_params,open(os.path.join(E,'fold_best_params.json'),'w'),indent=2)
# append experiment log
log=pd.read_csv(os.path.join(E,'experiment_log.csv'))
extra=pd.DataFrame([{'experiment_id':f'tune_{i:03d}','timestamp':'2026-11-22','stage':'nested_tuning',
 'model':r['model'],'features':r['feature_set'],'preprocessing':'pipeline-internal',
 'hyperparameters':r['best_params_full_train'],'cv_score':r['nested_cv_balanced_accuracy'],
 'validation_score':r['validation_balanced_accuracy'],'test_score':None,
 'training_time':r['seconds'],'notes':'nested StratifiedGroupKFold 5x3'} for i,r in res.iterrows()])
pd.concat([log,extra],ignore_index=True).to_csv(os.path.join(E,'experiment_log.csv'),index=False)
print('TOTAL',round(time.time()-t0all,1),'s',flush=True)
print(res[['candidate','nested_cv_balanced_accuracy','validation_balanced_accuracy',
           'validation_roc_auc']].sort_values('validation_balanced_accuracy',ascending=False).to_string(index=False))
