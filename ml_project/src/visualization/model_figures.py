"""All model-comparison and evaluation figures from saved experiment artifacts."""
import os, sys, json, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.metrics import (confusion_matrix, roc_curve, precision_recall_curve,
    average_precision_score, brier_score_loss)
from sklearn.calibration import calibration_curve
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from evaluation.metrics import compute_metrics

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
E=os.path.join(ROOT,'ml_project','experiments'); F=os.path.join(ROOT,'ml_project','figures')
T=os.path.join(ROOT,'ml_project','reports','tables'); P=os.path.join(ROOT,'ml_project','predictions')
for p in ('models','evaluation'): os.makedirs(os.path.join(F,p),exist_ok=True)
sns.set_theme(style='whitegrid'); plt.rcParams.update({'figure.dpi':120,'savefig.dpi':120})
BLUE,ORANGE='#2b6cb0','#dd6b20'
def save(fig,path):
    fig.tight_layout(); fig.savefig(path,bbox_inches='tight'); plt.close(fig)

# 1 benchmark comparison
B=pd.read_csv(os.path.join(E,'benchmark_results.csv')).dropna(subset=['balanced_accuracy'])
piv=B.pivot(index='model',columns='feature_set',values='balanced_accuracy')[['primary','compact','rich']]
fig,ax=plt.subplots(figsize=(11,7))
piv.plot(kind='barh',ax=ax,color=['#90cdf4',BLUE,'#1a365d'],width=.8)
ax.axvline(.5,color='r',ls='--',lw=1,label='chance')
ax.set_xlabel('5-fold grouped CV balanced accuracy (train subjects)')
ax.set_title('Model benchmark by feature set'); ax.legend()
save(fig,os.path.join(F,'models','benchmark_model_comparison.png'))

# 2 nested CV vs validation
TV=pd.read_csv(os.path.join(T,'nested_cv_summary.csv'))
fig,ax=plt.subplots(figsize=(10,5))
x=np.arange(len(TV)); w=.38
ax.bar(x-w/2,TV['nested_cv_balanced_accuracy'],w,label='nested grouped CV (train)',color=BLUE)
ax.bar(x+w/2,TV['validation_balanced_accuracy'],w,label='validation (18 subjects)',color=ORANGE)
ax.set_xticks(x); ax.set_xticklabels(TV['candidate'],rotation=45,ha='right',fontsize=8)
ax.set_ylabel('balanced accuracy'); ax.set_title('Nested CV vs validation performance')
ax.legend(); ax.axhline(.5,color='k',ls=':',lw=1)
save(fig,os.path.join(F,'models','nested_cv_vs_validation.png'))

# 3 repeated CV stability
R=pd.read_csv(os.path.join(T,'repeated_selection_cv.csv'))
fig,ax=plt.subplots(figsize=(8,4.5))
ax.barh(R['candidate'][::-1],R['mean_bacc'][::-1],xerr=R['sd_bacc'][::-1],
        color=BLUE,alpha=.85,capsize=4)
ax.axvline(.5,color='r',ls='--'); ax.set_xlabel('balanced accuracy (mean ± SD, 5×5 grouped CV)')
ax.set_title('Final-model selection stability (train+validation)')
save(fig,os.path.join(F,'models','repeated_cv_stability.png'))

# 4 test predictions
pred=pd.read_csv(os.path.join(P,'final_test_predictions.csv'))
yt=(pred['Class']=='ADHD').astype(int).to_numpy(); p=pred['p_ADHD'].to_numpy()
met=json.load(open(os.path.join(ROOT,'ml_project','models','best_model','metrics.json'),encoding='utf-8'))['metrics']

cm=confusion_matrix(yt,(p>=.5).astype(int),labels=[0,1])
fig,axs=plt.subplots(1,2,figsize=(10,4.2))
for ax,mat,title,fmt in [(axs[0],cm,'Confusion matrix (counts)','d'),
                          (axs[1],cm/cm.sum(axis=1,keepdims=True),'Row-normalized','.2f')]:
    sns.heatmap(mat,annot=True,fmt=fmt,cmap='Blues',cbar=False,ax=ax,
                xticklabels=['Control','ADHD'],yticklabels=['Control','ADHD'])
    ax.set_xlabel('Predicted'); ax.set_ylabel('True'); ax.set_title(title)
fig.suptitle('Final model — untouched test set (19 subjects)')
save(fig,os.path.join(F,'evaluation','confusion_matrix_test.png'))

fpr,tpr,_=roc_curve(yt,p)
fig,ax=plt.subplots(figsize=(5.5,5))
ax.plot(fpr,tpr,color=BLUE,lw=2,label=f'SVC-RBF (AUC={met["roc_auc"]:.3f})'); ax.plot([0,1],[0,1],'k--')
ax.set_xlabel('False positive rate'); ax.set_ylabel('True positive rate'); ax.set_title('ROC — test set'); ax.legend()
save(fig,os.path.join(F,'evaluation','roc_curve_test.png'))

pr,rc,_=precision_recall_curve(yt,p)
fig,ax=plt.subplots(figsize=(5.5,5))
ax.plot(rc,pr,color=ORANGE,lw=2,label=f'SVC-RBF (AP={met["pr_auc"]:.3f})')
ax.axhline(yt.mean(),color='k',ls='--',lw=1,label=f'baseline={yt.mean():.2f}')
ax.set_xlabel('Recall'); ax.set_ylabel('Precision'); ax.set_title('Precision–Recall — test set'); ax.legend()
save(fig,os.path.join(F,'evaluation','pr_curve_test.png'))

pt,pp=calibration_curve(yt,p,n_bins=4,strategy='quantile')
fig,ax=plt.subplots(figsize=(5.5,5))
ax.plot([0,1],[0,1],'k--'); ax.plot(pp,pt,'o-',color=BLUE)
ax.set_xlabel('Mean predicted probability'); ax.set_ylabel('Observed fraction')
ax.set_title(f'Calibration — test (Brier={met["brier"]:.3f})')
save(fig,os.path.join(F,'evaluation','calibration_curve_test.png'))

ths=np.linspace(.05,.95,37); vals=[]
for t in ths:
    m=compute_metrics(yt,p,t); vals.append([m['precision'],m['recall'],m['f1'],m['balanced_accuracy']])
vals=np.array(vals)
fig,ax=plt.subplots(figsize=(8,4.5))
for i,(lab,col) in enumerate(zip(['Precision','Recall','F1','Balanced accuracy'],[BLUE,ORANGE,'#38a169','#805ad5'])):
    ax.plot(ths,vals[:,i],label=lab,color=col)
ax.axvline(.5,color='k',ls=':'); ax.set_xlabel('Decision threshold'); ax.set_ylabel('metric')
ax.set_title('Threshold analysis — test set (descriptive)'); ax.legend()
save(fig,os.path.join(F,'evaluation','threshold_analysis.png'))

conf=pred['confidence'].to_numpy(); corr=pred['correct'].to_numpy()
fig,ax=plt.subplots(figsize=(7.5,4.5))
ax.scatter(conf[corr],np.ones(corr.sum())+np.random.default_rng(42).normal(0,.03,corr.sum()),
           color=BLUE,alpha=.7,label='correct')
ax.scatter(conf[~corr],np.zeros((~corr).sum())+np.random.default_rng(43).normal(0,.03,(~corr).sum()),
           color='#e53e3e',alpha=.9,label='incorrect')
ax.set_yticks([0,1]); ax.set_yticklabels(['incorrect','correct']); ax.set_xlabel('prediction confidence')
ax.set_title('Confidence vs correctness — test set'); ax.legend()
save(fig,os.path.join(F,'evaluation','confidence_analysis.png'))

errs=pred[~pred['correct']].copy()
errs.to_csv(os.path.join(ROOT,'ml_project','reports','tables','test_error_cases.csv'),index=False)
fig,ax=plt.subplots(figsize=(8,3.5))
ax.hist([conf[corr],conf[~corr]],bins=12,label=['correct','incorrect'],color=[BLUE,'#e53e3e'])
ax.set_xlabel('confidence'); ax.set_ylabel('subjects'); ax.set_title('Confidence distribution by outcome'); ax.legend()
save(fig,os.path.join(F,'evaluation','error_confidence_histogram.png'))

# learning curve
L=np.load(os.path.join(E,'learning_curve.npz'))
fig,ax=plt.subplots(figsize=(7,4.5))
ax.plot(L['sizes'],L['train'].mean(1),'o-',label='train',color=BLUE)
ax.fill_between(L['sizes'],L['train'].mean(1)-L['train'].std(1),L['train'].mean(1)+L['train'].std(1),alpha=.15,color=BLUE)
ax.plot(L['sizes'],L['val'].mean(1),'o-',label='grouped CV validation',color=ORANGE)
ax.fill_between(L['sizes'],L['val'].mean(1)-L['val'].std(1),L['val'].mean(1)+L['val'].std(1),alpha=.15,color=ORANGE)
ax.set_xlabel('training subjects'); ax.set_ylabel('balanced accuracy'); ax.set_title('Learning curve — final model')
ax.legend()
save(fig,os.path.join(F,'evaluation','learning_curve.png'))

for nm,lab in [('C','C'),('gamma','gamma')]:
    V=np.load(os.path.join(E,f'validation_curve_{nm}.npz'))
    fig,ax=plt.subplots(figsize=(7,4.5))
    ax.semilogx(V['vals'],V['train'].mean(1),'o-',label='train',color=BLUE)
    ax.semilogx(V['vals'],V['val'].mean(1),'o-',label='grouped CV val',color=ORANGE)
    ax.fill_between(V['vals'],V['val'].mean(1)-V['val'].std(1),V['val'].mean(1)+V['val'].std(1),alpha=.15,color=ORANGE)
    ax.set_xlabel(lab); ax.set_ylabel('balanced accuracy'); ax.set_title(f'Validation curve — {lab}')
    ax.legend()
    save(fig,os.path.join(F,'evaluation',f'validation_curve_{nm}.png'))

print('Figures written')
