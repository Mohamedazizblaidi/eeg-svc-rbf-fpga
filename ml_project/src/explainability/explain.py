"""Permutation importance + SHAP + individual explanation for the final SVC-RBF model."""
import os, sys, json, warnings
import numpy as np, pandas as pd, joblib, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
warnings.filterwarnings('ignore')

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'ml_project','src'))
F=os.path.join(ROOT,'ml_project','figures','explainability'); T=os.path.join(ROOT,'ml_project','reports','tables')
os.makedirs(F,exist_ok=True)
SEED=42
D=os.path.join(ROOT,'ml_project','data','interim'); SP=os.path.join(ROOT,'ml_project','data','splits')
S=pd.read_csv(os.path.join(D,'subject_features.csv'),dtype={'ID':str,'Class':str})
meta=json.load(open(os.path.join(D,'subject_feature_metadata.json'),encoding='utf-8'))
rich=meta['feature_groups']['rich']
ids={n:set(pd.read_csv(os.path.join(SP,f'{n}_subjects.csv'),dtype=str)['ID']) for n in ['train','validation','test']}
tr=S[S.ID.isin(ids['train']|ids['validation'])]; va=S[S.ID.isin(ids['validation'])]
y=(tr['Class']=='ADHD').astype(int).to_numpy(); yv=(va['Class']=='ADHD').astype(int).to_numpy()
Xtr=tr[rich].to_numpy(); Xv=va[rich].to_numpy()
model=joblib.load(os.path.join(ROOT,'ml_project','models','best_model','model.joblib'))
expl=json.load(open(os.path.join(ROOT,'ml_project','models','best_model','explanation.json'),encoding='utf-8'))
selected=expl['selected_features']

# --- permutation importance ---
PI=pd.read_csv(os.path.join(T,'permutation_importance.csv')).sort_values('importance',ascending=False)
top=PI.head(20).iloc[::-1]
fig,ax=plt.subplots(figsize=(8,7))
ax.barh(top['feature'],top['importance'],xerr=top['std'],color='#2b6cb0',alpha=.85)
ax.set_xlabel('decrease in balanced accuracy (20 permutations, validation set)')
ax.set_title('Permutation importance — final SVC-RBF')
fig.tight_layout(); fig.savefig(os.path.join(F,'permutation_importance.png'),bbox_inches='tight'); plt.close(fig)

# --- scaled/selected matrices for SHAP ---
sc=model.named_steps['scale']; sel=model.named_steps['select']; svc=model.named_steps['model']
Xtr_s=sel.transform(sc.transform(Xtr)); Xv_s=sel.transform(sc.transform(Xv))
def f(z): return svc.predict_proba(z)[:,1]

try:
    import shap
    bg=shap.sample(Xtr_s,20,random_state=SEED)
    explainer=shap.KernelExplainer(f,bg,feature_names=selected)
    sv=explainer.shap_values(Xv_s,nsamples=300,silent=True)
    sv=np.asarray(sv)
    imp=np.abs(sv).mean(axis=0)
    order=np.argsort(imp)[::-1][:15][::-1]
    fig,ax=plt.subplots(figsize=(8,7))
    ax.barh(np.array(selected)[order],imp[order],color='#dd6b20',alpha=.85)
    ax.set_xlabel('mean |SHAP value| (P ADHD)'); ax.set_title('SHAP global importance — final SVC-RBF')
    fig.tight_layout(); fig.savefig(os.path.join(F,'shap_global_importance.png'),bbox_inches='tight'); plt.close(fig)
    # beeswarm-style scatter
    fig,ax=plt.subplots(figsize=(9,7))
    for i in range(Xv_s.shape[1]):
        ax.scatter(sv[:,i],np.full(len(sv),i),c=Xv_s[:,i],cmap='coolwarm',s=18,alpha=.7)
    ax.set_yticks(range(len(selected))); ax.set_yticklabels(selected,fontsize=7)
    ax.axvline(0,color='k',lw=.7); ax.set_xlabel('SHAP value (effect on P ADHD)')
    ax.set_title('SHAP summary — all selected features (validation subjects)')
    fig.tight_layout(); fig.savefig(os.path.join(F,'shap_beeswarm.png'),bbox_inches='tight'); plt.close(fig)
    np.save(os.path.join(ROOT,'ml_project','experiments','shap_values.npy'),sv)
    # individual waterfall for most confidently predicted validation subject
    pv=f(Xv_s); idx=int(np.argmax(np.abs(pv-0.5)))
    contrib=pd.Series(sv[idx],index=selected).sort_values(key=abs,ascending=False).head(12)
    fig,ax=plt.subplots(figsize=(8,5))
    ax.barh(contrib.index[::-1],contrib.values[::-1],
            color=['#dd6b20' if v>0 else '#2b6cb0' for v in contrib.values[::-1]])
    ax.axvline(0,color='k',lw=.7); ax.set_xlabel('SHAP value')
    ax.set_title(f'Individual explanation — validation subject {va.ID.iloc[idx]} (P ADHD={pv[idx]:.2f})')
    fig.tight_layout(); fig.savefig(os.path.join(F,'shap_individual.png'),bbox_inches='tight'); plt.close(fig)
    pd.DataFrame({'subject':va.ID.iloc[idx],'feature':contrib.index,'shap_value':contrib.values}
                 ).to_csv(os.path.join(T,'shap_individual_explanation.csv'),index=False)
    print('SHAP done')
except Exception as e:
    print('SHAP failed:',type(e).__name__,e)

# --- top features summary table ---
topf=PI.head(15)[['feature','importance','std']].copy()
topf.to_csv(os.path.join(T,'top_features_summary.csv'),index=False)
print(topf.head(10).to_string(index=False))
