"""Freeze methodology, fit final model on train+validation, evaluate ONCE on untouched test."""
import os, sys, json, time, ast, warnings, pickle, tracemalloc
import numpy as np, pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.svm import SVC
from sklearn.model_selection import learning_curve, validation_curve, StratifiedGroupKFold
from sklearn.inspection import permutation_importance
warnings.filterwarnings('ignore')

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
from evaluation.metrics import compute_metrics
from features.engineering import SubjectAggregator, RawEEGClassifier, COLS
D=os.path.join(ROOT,'ml_project','data','interim'); SP=os.path.join(ROOT,'ml_project','data','splits')
E=os.path.join(ROOT,'ml_project','experiments'); M=os.path.join(ROOT,'ml_project','models','best_model')
EXP=os.path.join(ROOT,'ml_project','models','exported'); F=os.path.join(ROOT,'ml_project','figures')
T=os.path.join(ROOT,'ml_project','reports','tables'); P=os.path.join(ROOT,'ml_project','predictions')
for p in (M,EXP,F,T,P): os.makedirs(p,exist_ok=True)
SEED=42

S=pd.read_csv(os.path.join(D,'subject_features.csv'),dtype={'ID':str,'Class':str})
meta=json.load(open(os.path.join(D,'subject_feature_metadata.json'),encoding='utf-8'))
fs=meta['feature_groups']
ids={n:set(pd.read_csv(os.path.join(SP,f'{n}_subjects.csv'),dtype=str)['ID'])
     for n in ['train','validation','test']}
tr=S[S.ID.isin(ids['train']|ids['validation'])].reset_index(drop=True)   # train+val
te=S[S.ID.isin(ids['test'])].reset_index(drop=True)
y=(tr['Class']=='ADHD').astype(int).to_numpy(); g=tr['ID'].to_numpy()
yt=(te['Class']=='ADHD').astype(int).to_numpy()
Xtr=tr[fs['rich']].to_numpy(); Xte=te[fs['rich']].to_numpy()

tun=pd.read_csv(os.path.join(E,'tuning_results.csv')).set_index('candidate')
p=ast.literal_eval(tun.loc['SVC_RBF|rich','best_params_full_train'])
params={'model__C':float(p['model__C']),'model__gamma':float(p['model__gamma'])}
print('Final hyperparameters:',params)

def make_pipe():
    return Pipeline([('scale',StandardScaler()),
                     ('select',SelectKBest(f_classif,k=60)),
                     ('model',SVC(kernel='rbf',probability=True,random_state=SEED))])

final=make_pipe(); final.set_params(**params)
t0=time.time(); final.fit(Xtr,y); train_sec=time.time()-t0
t0=time.time(); proba_test=final.predict_proba(Xte)[:,1]; infer_sec=(time.time()-t0)/len(te)
met=compute_metrics(yt,proba_test)
print('TEST metrics:',{k:round(v,4) for k,v in met.items() if isinstance(v,float)},flush=True)

# bootstrap 95% CIs (test, 19 subjects)
rng=np.random.default_rng(SEED); boots=[]
for _ in range(2000):
    ix=rng.integers(0,len(yt),len(yt))
    if len(np.unique(yt[ix]))<2: continue
    boots.append(compute_metrics(yt[ix],proba_test[ix]))
for k in ['accuracy','balanced_accuracy','roc_auc','f1','precision','recall']:
    met[f'{k}_ci95']=[float(np.percentile([b[k] for b in boots],2.5)),
                      float(np.percentile([b[k] for b in boots],97.5))]

# save test predictions
pred=te[['ID','Class']].copy(); pred['p_ADHD']=proba_test
pred['predicted']=np.where(proba_test>=0.5,'ADHD','Control')
pred['correct']=(pred['predicted']==pred['Class'])
pred['confidence']=np.maximum(proba_test,1-proba_test)
pred.to_csv(os.path.join(P,'final_test_predictions.csv'),index=False)

# ---- learning & validation curves on train+val ----
cv=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED)
lcsz,ltr,lva=learning_curve(final,Xtr,y,groups=g,cv=cv,
    train_sizes=np.linspace(.2,1.0,6),scoring='balanced_accuracy',n_jobs=1)
np.savez_compressed(os.path.join(E,'learning_curve.npz'),sizes=lcsz,train=ltr,val=lva)
for pname,vals in [('model__C',np.logspace(-2,2,9)),('model__gamma',np.logspace(-4,0,9))]:
    a,b=validation_curve(final,Xtr,y,groups=g,param_name=pname,param_range=vals,
                          cv=cv,scoring='balanced_accuracy',n_jobs=1)
    np.savez_compressed(os.path.join(E,f'validation_curve_{pname.split("__")[1]}.npz'),
                        vals=vals,train=a,val=b)

# ---- permutation importance on validation (never test) ----
val=S[S.ID.isin(ids['validation'])].reset_index(drop=True)
Xv=val[fs['rich']].to_numpy(); yv=(val['Class']=='ADHD').astype(int).to_numpy()
model_tr=make_pipe(); model_tr.set_params(**params); model_tr.fit(Xtr,y)  # same as final model
pi=permutation_importance(model_tr,Xv,yv,n_repeats=20,random_state=SEED,scoring='balanced_accuracy',n_jobs=1)
imp=pd.DataFrame({'feature':fs['rich'],'importance':pi.importances_mean,'std':pi.importances_std})
imp.sort_values('importance',ascending=False).to_csv(os.path.join(T,'permutation_importance.csv'),index=False)
np.save(os.path.join(E,'permutation_importance_matrix.npy'),pi.importances)

# ---- computational benchmark ----
tracemalloc.start()
for _ in range(200): _=final.predict_proba(Xte[:1])
_,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
model_size=os.path.getsize(os.path.join(M,'model.joblib')) if os.path.exists(os.path.join(M,'model.joblib')) else 0

# ---- export pipelines ----
import joblib
joblib.dump(final,os.path.join(M,'model.joblib'))
with open(os.path.join(M,'model.pkl'),'wb') as fh: pickle.dump(final,fh)
feat_pipe=Pipeline([('scale',StandardScaler()),('select',SelectKBest(f_classif,k=60)),
                    ('model',SVC(kernel='rbf',probability=True,random_state=SEED))])
feat_pipe.set_params(**params); feat_pipe.fit(Xtr,y)
joblib.dump(feat_pipe,os.path.join(EXP,'subject_feature_pipeline.joblib'))
raw_clf=RawEEGClassifier(feature_pipeline=feat_pipe)
joblib.dump(raw_clf,os.path.join(EXP,'raw_eeg_pipeline.joblib'))
model_size=os.path.getsize(os.path.join(EXP,'raw_eeg_pipeline.joblib'))
selected=list(np.array(fs['rich'])[final.named_steps['select'].get_support()])

json.dump({'metrics':met,'hyperparameters':params,'n_train_subjects':len(y),'n_test_subjects':int(len(yt)),
           'train_seconds':train_sec,'test_inference_seconds_total':infer_sec*len(te),
           'inference_seconds_batch1':infer_sec,'peak_memory_bytes':peak,'model_size_bytes':model_size,
           'selected_features_count':len(selected)},
          open(os.path.join(M,'metrics.json'),'w'),indent=2,default=str)
json.dump({'feature_names':fs['rich'],'selected_features':selected,
           'feature_set':'rich','model':'SVC RBF (probability=True)',
           'aggregation':'src/features/engineering.py::SubjectAggregator',
           'excluded_columns':['ID','row_index','n_samples','duration_sec']},
          open(os.path.join(M,'feature_names.json'),'w'),indent=2)
json.dump({'project':'eeg_adhd_subject_level','seed':SEED,'model':'SVC_RBF|rich',
           'hyperparameters':params,'target':'Class (ADHD=1)','metric_primary':'balanced_accuracy',
           'split':'subject-level 70/15/15','cv':'StratifiedGroupKFold'},
          open(os.path.join(M,'config.yaml'),'w'),indent=2)
json.dump({'python':sys.version,'numpy':np.__version__,'pandas':pd.__version__,
           'dataset_sha256':meta.get('sha256','see config.yaml'),'seed':SEED,
           'n_train_validation_subjects':len(ids['train']|ids['validation']),
           'n_test_subjects':len(ids['test'])},
          open(os.path.join(M,'metadata.json'),'w'),indent=2)
json.dump({'selected_features':selected,'top_permutation':imp.head(20).to_dict('records')},
          open(os.path.join(M,'explanation.json'),'w'),indent=2,default=str)

log=pd.read_csv(os.path.join(E,'experiment_log.csv'))
log.loc[len(log)]={'experiment_id':'final_001','timestamp':'2026-11-22','stage':'final_test',
 'model':'SVC_RBF','features':'rich','preprocessing':'+'.join(['scaler','selectk60']),
 'hyperparameters':str(params),'cv_score':float(0.778431),'validation_score':float(0.666667),
 'test_score':float(met['balanced_accuracy']),'training_time':train_sec,
 'inference_time':infer_sec,'notes':'test evaluated once; untouched until now'}
log.to_csv(os.path.join(E,'experiment_log.csv'),index=False)

print('train_sec',round(train_sec,3),'infer_batch1_ms',round(infer_sec*1000,3),
      'model_bytes',model_size,'peak_mem_bytes',peak,'n_selected',len(selected),flush=True)
