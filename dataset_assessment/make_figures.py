"""Generate assessment figures. No model training is performed."""
import os, json, numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(OUT, 'figures')
os.makedirs(FIG, exist_ok=True)
COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
dtype = {c:'float32' for c in COLS}; dtype['Class']='string'; dtype['ID']='string'
df = pd.read_csv(CSV, dtype=dtype)
p1 = json.load(open(os.path.join(OUT,'profile_full.json'),encoding='utf-8'))
p2 = json.load(open(os.path.join(OUT,'profile_pass2.json'),encoding='utf-8'))
p5 = json.load(open(os.path.join(OUT,'profile_pass5.json'),encoding='utf-8'))
plt.rcParams.update({'figure.dpi':110,'axes.grid':True,'grid.alpha':0.3,'font.size':9,
                     'axes.spines.top':False,'axes.spines.right':False})
BLUE,ORANGE,GRAY='#2b6cb0','#dd6b20','#718096'

def save(fig,name):
    fig.tight_layout(); fig.savefig(os.path.join(FIG,name),bbox_inches='tight'); plt.close(fig)

# 1. dataset size overview
fig,ax=plt.subplots(figsize=(7,3.6))
labels=['Rows (samples)','Unique subjects','Raw features','ID bins']
vals=[len(df),df['ID'].nunique(),len(COLS),121]
ax.bar(labels,vals,color=[BLUE,ORANGE,GRAY,'#38a169'])
ax.set_yscale('log'); ax.set_ylabel('count (log scale)')
ax.set_title('Dataset size overview')
for i,v in enumerate(vals): ax.text(i,v,format(v,','),ha='center',va='bottom',fontsize=9)
save(fig,'01_dataset_size_overview.png')

# 2. class distribution row vs subject
subj=df.groupby('ID')['Class'].first()
fig,ax=plt.subplots(figsize=(6.5,3.6))
x=np.arange(2); w=0.35
rowv=[p1['class_counts']['ADHD'],p1['class_counts']['Control']]
subv=[(subj=='ADHD').sum(),(subj=='Control').sum()]
b1=ax.bar(x-w/2,rowv,w,label='Rows',color=BLUE)
b2=ax.bar(x+w/2,[v*15000 for v in subv],w,label='Subjects (×15,000 scale)',color=ORANGE)
ax.set_xticks(x); ax.set_xticklabels(['ADHD','Control']); ax.set_ylabel('count')
ax.set_title('Class distribution: rows vs independent subjects')
ax.legend(); ax.text(0,rowv[0],f'{rowv[0]:,}',ha='center',va='bottom',fontsize=8)
ax.text(1,rowv[1],f'{rowv[1]:,}',ha='center',va='bottom',fontsize=8)
save(fig,'02_class_distribution.png')

# 3. missingness
fig,ax=plt.subplots(figsize=(8,3.2))
miss=[p1['missing_per_col'][c] for c in df.columns]
ax.bar(df.columns,miss,color=BLUE); ax.set_ylim(-0.5,2)
ax.set_title('Missing values per column (all zero)'); ax.set_ylabel('missing count')
ax.tick_params(axis='x',rotation=45)
save(fig,'03_missingness.png')

# 4. feature distributions (box, sampled)
samp=df[COLS].sample(n=min(50000,len(df)),random_state=1)
fig,ax=plt.subplots(figsize=(11,4.2))
ax.boxplot([samp[c].to_numpy() for c in COLS],labels=COLS,showfliers=False,patch_artist=True,
           boxprops=dict(facecolor=BLUE,alpha=0.6),medianprops=dict(color='black'))
ax.set_title('Feature distributions (50k-row sample, outliers hidden)'); ax.set_ylabel('value')
ax.tick_params(axis='x',rotation=60)
save(fig,'04_feature_distributions.png')

# 5. feature cardinality
uniq=[p1['numeric'][c]['n_unique'] for c in COLS]
fig,ax=plt.subplots(figsize=(9,3.6))
ax.bar(COLS,uniq,color=GRAY); ax.axhline(len(df),color='r',ls='--',lw=1,label='row count')
ax.set_title('Feature cardinality: unique values per feature'); ax.set_ylabel('unique values')
ax.tick_params(axis='x',rotation=60); ax.legend(); ax.set_yscale('log')
save(fig,'05_feature_cardinality.png')

# 6. rows per subject
cnt=df.groupby('ID').size(); cls=df.groupby('ID')['Class'].first()
fig,ax=plt.subplots(figsize=(10,3.8))
colors=[ORANGE if c=='ADHD' else BLUE for c in cls]
ax.bar(range(len(cnt)),cnt.values,color=colors,width=1.0)
ax.set_title('Rows per subject (ordered as in file)'); ax.set_ylabel('rows')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=ORANGE,label='ADHD'),Patch(color=BLUE,label='Control')])
save(fig,'06_subject_row_distribution.png')

# 7. subjects per class
fig,ax=plt.subplots(figsize=(5,3.4))
ax.bar(['ADHD','Control'],[61,60],color=[ORANGE,BLUE])
ax.set_title('Independent subjects per class'); ax.set_ylabel('subjects')
for i,v in enumerate([61,60]): ax.text(i,v,str(v),ha='center',va='bottom')
save(fig,'07_group_distribution.png')

# 8. lag1 autocorrelation by class (temporal distribution)
S=pd.read_csv(os.path.join(OUT,'tables','subject_allchannel_temporal.csv'))
S['lag1_mean']=S[[c+'_lag1' for c in COLS]].mean(axis=1)
fig,ax=plt.subplots(figsize=(7,3.8))
for c,col in [('ADHD',ORANGE),('Control',BLUE)]:
    ax.hist(S.loc[S['class']==c,'lag1_mean'],bins=18,alpha=0.65,label=c,color=col)
ax.set_title('Subject-level mean lag-1 autocorrelation by class'); ax.set_xlabel('mean lag-1 autocorrelation')
ax.legend()
save(fig,'08_temporal_lag1_by_class.png')

# 9. correlation heatmap
corr=pd.read_csv(os.path.join(OUT,'tables','feature_correlation.csv'),index_col=0)
fig,ax=plt.subplots(figsize=(8,6.5))
im=ax.imshow(corr.values,cmap='RdBu_r',vmin=-1,vmax=1)
ax.set_xticks(range(len(COLS))); ax.set_yticks(range(len(COLS)))
ax.set_xticklabels(COLS,rotation=90); ax.set_yticklabels(COLS)
fig.colorbar(im,ax=ax,shrink=0.8,label='Pearson r')
ax.set_title('Feature correlation (200k-row sample)')
save(fig,'09_correlation_heatmap.png')

# 10. outliers / value ranges
fig,ax=plt.subplots(figsize=(9,3.8))
rng=[(p1['numeric'][c]['q01'],p1['numeric'][c]['q99']) for c in COLS]
ax.barh(range(len(COLS)),[b-a for a,b in rng],left=[a for a,b in rng],color=BLUE,alpha=0.7)
mx=[p1['numeric'][c]['max'] for c in COLS]
ax.scatter(mx,range(len(COLS)),color='r',marker='x',label='max (extreme outlier)')
ax.set_yticks(range(len(COLS))); ax.set_yticklabels(COLS)
ax.set_xlabel('value'); ax.set_title('1st–99th percentile range vs extreme maxima'); ax.legend()
save(fig,'10_outlier_ranges.png')

# 11. subject-level effect sizes
d1=p5['lag1_cohens_d_all_channels']; d2=p5['std_cohens_d_all_channels']
fig,ax=plt.subplots(figsize=(10,3.8))
x=np.arange(len(COLS)); w=0.4
ax.bar(x-w/2,[d1[c] for c in COLS],w,label='lag-1 autocorr (ADHD−Control)',color=ORANGE)
ax.bar(x+w/2,[d2[c] for c in COLS],w,label='std (ADHD−Control)',color=BLUE)
ax.axhline(0,color='k',lw=0.8); ax.axhline(0.2,color='gray',ls=':',lw=1); ax.axhline(-0.2,color='gray',ls=':',lw=1)
ax.set_xticks(x); ax.set_xticklabels(COLS,rotation=60); ax.set_ylabel("Cohen's d")
ax.set_title('Subject-level class effect sizes (descriptive)'); ax.legend()
save(fig,'11_subject_effect_sizes.png')

# 12. ID number vs class (metadata leakage)
sub=pd.read_csv(os.path.join(OUT,'tables','subject_table.csv'))
fig,ax=plt.subplots(figsize=(9,3.8))
for c,col in [('ADHD',ORANGE),('Control',BLUE)]:
    ax.scatter(sub.loc[sub.cls==c,'id_num'],np.full(int((sub.cls==c).sum()),1 if c=='ADHD' else 2),
               alpha=0.8,color=col,label=c,s=28)
ax.set_yticks([1,2]); ax.set_yticklabels(['ADHD','Control']); ax.set_xlabel('numeric part of ID')
ax.set_title('Subject ID number vs class (ID encodes cohort)'); ax.legend()
save(fig,'12_id_class_leakage.png')

# 13. file ordering / class blocks
fig,ax=plt.subplots(figsize=(9,2.6))
c=(df['Class'].values=='Control').astype(int)
ax.imshow(c[None,:],aspect='auto',cmap='bwr',interpolation='nearest')
ax.set_yticks([]); ax.set_xlabel('row index'); ax.set_title('File row ordering: ADHD block then Control block (blue=Control)')
save(fig,'13_file_ordering.png')

print('Figures written to',FIG)
print(os.listdir(FIG))
