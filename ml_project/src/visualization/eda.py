"""Exploratory data analysis on the subject-level table (descriptive only)."""
import os, json, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.preprocessing import StandardScaler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
D = os.path.join(ROOT,'ml_project','data','interim')
F = os.path.join(ROOT,'ml_project','figures'); T = os.path.join(ROOT,'ml_project','reports','tables')
for p in ('dataset','distributions','correlations'): os.makedirs(os.path.join(F,p),exist_ok=True)
os.makedirs(T,exist_ok=True)
S = pd.read_csv(os.path.join(D,'subject_features.csv'),dtype={'ID':str,'Class':str})
meta = json.load(open(os.path.join(D,'subject_feature_metadata.json'),encoding='utf-8'))
primary = meta['feature_groups']['primary']
compact = meta['feature_groups']['compact']
sns.set_theme(style='whitegrid', context='notebook')
plt.rcParams.update({'figure.dpi':120,'savefig.dpi':120})
BLUE,ORANGE='#2b6cb0','#dd6b20'

def save(fig,path):
    fig.tight_layout(); fig.savefig(path,bbox_inches='tight'); plt.close(fig)

# 1 target distribution (subjects)
fig,ax=plt.subplots(figsize=(5.5,4))
c=S['Class'].value_counts()
b=ax.bar(c.index,c.values,color=[ORANGE,BLUE])
ax.set_title('Target distribution — independent subjects (n=121)'); ax.set_ylabel('subjects')
for rect,v in zip(b,c.values): ax.text(rect.get_x()+rect.get_width()/2,v,str(v),ha='center',va='bottom')
save(fig,os.path.join(F,'dataset','target_distribution_subjects.png'))

# 2 recording duration by class (now explained by task protocol)
fig,ax=plt.subplots(figsize=(7,4))
for cls,col in [('ADHD',ORANGE),('Control',BLUE)]:
    ax.hist(S.loc[S['Class']==cls,'duration_sec'],bins=16,alpha=.65,label=cls,color=col)
ax.set_xlabel('recording duration (s) at 128 Hz'); ax.set_ylabel('subjects')
ax.set_title('Recording duration by class (task-performance dependent)'); ax.legend()
save(fig,os.path.join(F,'dataset','recording_duration_by_class.png'))

# 3 feature distributions (selected scale-free features)
sel=['Fp1__log_std','Fp1__acf1','Cz__acf1','Fz__acf1','P7__log_std','Fp1__spectral_entropy']
fig,axes=plt.subplots(2,3,figsize=(12,6))
for ax,col in zip(axes.ravel(),sel):
    for cls,c0 in [('ADHD',ORANGE),('Control',BLUE)]:
        ax.hist(S.loc[S['Class']==cls,col],bins=18,alpha=.6,label=cls,color=c0)
    ax.set_title(col,fontsize=9); ax.legend(fontsize=7)
fig.suptitle('Selected subject-level feature distributions by class')
save(fig,os.path.join(F,'distributions','selected_feature_distributions.png'))

# 4 box plots by class for top-discriminating primary features
from scipy.stats import ttest_ind
eff=[]
for col in compact:
    a=S.loc[S['Class']=='ADHD',col]; b=S.loc[S['Class']=='Control',col]
    p=np.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
    eff.append((col,(a.mean()-b.mean())/p if p>0 else 0))
eff=sorted(eff,key=lambda t:abs(t[1]),reverse=True)
top=[e[0] for e in eff[:8]]
fig,axes=plt.subplots(2,4,figsize=(14,6))
for ax,col in zip(axes.ravel(),top):
    sns.boxplot(data=S,x='Class',y=col,ax=ax,palette={'ADHD':ORANGE,'Control':BLUE},width=.5)
    ax.set_title(col,fontsize=8); ax.set_xlabel(''); ax.set_ylabel('')
fig.suptitle('Largest subject-level univariate class effects (descriptive, not selected)')
save(fig,os.path.join(F,'distributions','top_features_by_class.png'))

# 5 correlation heatmap (primary features, first 19 channels x acf1/log_std grouped)
corr=S[primary].corr()
fig,ax=plt.subplots(figsize=(10,8))
sns.heatmap(corr,cmap='RdBu_r',vmin=-1,vmax=1,ax=ax,cbar_kws={'shrink':.8},
            xticklabels=False,yticklabels=False)
ax.set_title('Correlation of 38 primary subject-level features')
save(fig,os.path.join(F,'correlations','primary_correlation_heatmap.png'))

# 6 effect size table
effdf=pd.DataFrame(eff,columns=['feature','cohens_d'])
effdf['abs_d']=effdf['cohens_d'].abs()
effdf.to_csv(os.path.join(T,'subject_univariate_effect_sizes.csv'),index=False)

# 7 PCA / t-SNE (diagnostic only)
X=StandardScaler().fit_transform(S[compact].to_numpy())
y=(S['Class']=='ADHD').astype(int).to_numpy()
pca=PCA(n_components=2,random_state=42).fit_transform(X)
fig,axes=plt.subplots(1,2,figsize=(12,5))
for ax,Z,title in [(axes[0],pca,'PCA')]:
    ax.scatter(Z[y==0,0],Z[y==0,1],c=BLUE,label='Control',alpha=.8)
    ax.scatter(Z[y==1,0],Z[y==1,1],c=ORANGE,label='ADHD',alpha=.8)
    ax.set_title(f'{title} of subject-level features'); ax.legend(); ax.set_xlabel('PC1'); ax.set_ylabel('PC2')
try:
    ts=TSNE(n_components=2,perplexity=25,init='pca',random_state=42,learning_rate='auto').fit_transform(X)
    axes[1].scatter(ts[y==0,0],ts[y==0,1],c=BLUE,label='Control',alpha=.8)
    axes[1].scatter(ts[y==1,0],ts[y==1,1],c=ORANGE,label='ADHD',alpha=.8)
    axes[1].set_title('t-SNE of subject-level features'); axes[1].legend()
    axes[1].set_xlabel('dim1'); axes[1].set_ylabel('dim2')
except Exception as e:
    axes[1].set_title(f't-SNE unavailable: {e}')
save(fig,os.path.join(F,'dataset','pca_tsne_subjects.png'))

# 8 outlier overview (robust z of subject features)
Z=(S[compact]-S[compact].median())/(1.4826*(S[compact]-S[compact].median()).abs().median()+1e-9)
n_out=(Z.abs()>5).sum(axis=1)
fig,ax=plt.subplots(figsize=(8,4))
ax.bar(S['ID'],n_out,color=[ORANGE if c=='ADHD' else BLUE for c in S['Class']])
ax.set_title('Count of |robust z|>5 per subject (compact features)'); ax.set_ylabel('count'); ax.set_xlabel('subject ID')
ax.tick_params(axis='x',labelrotation=90,labelsize=6)
save(fig,os.path.join(F,'dataset','subject_outlier_counts.png'))

# 9 descriptives table
desc=S[compact].agg(['mean','std','median','min','max']).T
desc.to_csv(os.path.join(T,'subject_feature_descriptives.csv'))

summary={
 'n_subjects':len(S),'class_counts':{str(k):int(v) for k,v in S['Class'].value_counts().items()},
 'duration_sec_by_class':{str(c):{'median':float(g.median()),'min':float(g.min()),'max':float(g.max())}
     for c,g in S.groupby('Class')['duration_sec']},
 'top_abs_effects':[{'feature':f,'d':round(float(d),3)} for f,d in eff[:12]],
 'n_features_rich':len(meta['feature_groups']['rich']),
 'n_subjects_with_outlier_features':int((n_out>0).sum()),
}
json.dump(summary,open(os.path.join(T,'eda_summary.json'),'w'),indent=2)
print(json.dumps(summary,indent=2)[:2500])
