"""Pass 5: all-channel subject-level temporal effects, confounds, outliers."""
import os, json, numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))
COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
dtype = {c:'float32' for c in COLS}; dtype['Class']='string'; dtype['ID']='string'
df = pd.read_csv(CSV, dtype=dtype)
res={}

# lag1 autocorr and std for all channels, per subject
records=[]
for sid, g in df.groupby('ID', sort=False):
    r={'ID':sid,'class':g['Class'].iloc[0],'n_rows':len(g)}
    for c in COLS:
        v=g[c].to_numpy(dtype=float)
        r[c+'_lag1']=float(np.corrcoef(v[:-1],v[1:])[0,1])
        r[c+'_std']=float(v.std())
    records.append(r)
S=pd.DataFrame(records)
S.to_csv(os.path.join(OUT,'tables','subject_allchannel_temporal.csv'),index=False)

def cohen(col):
    a=S.loc[S['class']=='ADHD',col]; b=S.loc[S['class']=='Control',col]
    p=np.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
    return float((a.mean()-b.mean())/p) if p>0 else 0.0

res['lag1_cohens_d_all_channels']={c:cohen(c+'_lag1') for c in COLS}
res['std_cohens_d_all_channels']={c:cohen(c+'_std') for c in COLS}
res['lag1_d_summary']={'min':float(min(res['lag1_cohens_d_all_channels'].values())),
    'median':float(np.median(list(res['lag1_cohens_d_all_channels'].values()))),
    'max':float(max(res['lag1_cohens_d_all_channels'].values())),
    'mean_abs':float(np.mean([abs(v) for v in res['lag1_cohens_d_all_channels'].values()]))}
res['std_d_summary']={'min':float(min(res['std_cohens_d_all_channels'].values())),
    'median':float(np.median(list(res['std_cohens_d_all_channels'].values()))),
    'max':float(max(res['std_cohens_d_all_channels'].values())),
    'mean_abs':float(np.mean([abs(v) for v in res['std_cohens_d_all_channels'].values()]))}

# confound: correlation of n_rows with lag1 (mean across channels) and std
S['lag1_mean']=S[[c+'_lag1' for c in COLS]].mean(axis=1)
S['std_mean']=S[[c+'_std' for c in COLS]].mean(axis=1)
res['confound_correlations']={
    'nrows_vs_lag1_mean':float(S['n_rows'].corr(S['lag1_mean'])),
    'nrows_vs_std_mean':float(S['n_rows'].corr(S['std_mean'])),
    'lag1_mean_by_class':{str(c):float(g['lag1_mean'].mean()) for c,g in S.groupby('class')},
    'std_mean_by_class':{str(c):float(g['std_mean'].mean()) for c,g in S.groupby('class')},
}

# outliers: values beyond global p1/p99 per channel
out={}
for c in COLS:
    s=df[c]
    lo,hi=s.quantile(0.01),s.quantile(0.99)
    out[c]={'n_below_p1':int((s<lo).sum()),'n_above_p99':int((s>hi).sum()),
            'max':float(s.max()),'min':float(s.min())}
res['outliers']=out
res['n_cells_beyond_abs_5000']=int((df[COLS].abs()>5000).sum().sum())
res['n_rows_with_any_abs_gt_5000']=int((df[COLS].abs()>5000).any(axis=1).sum())

print(json.dumps({k:v for k,v in res.items() if k!='outliers'},indent=2,default=str))
print('rows with any |value|>5000:',res['n_rows_with_any_abs_gt_5000'],'of',len(df))
with open(os.path.join(OUT,'profile_pass5.json'),'w',encoding='utf-8') as fh:
    json.dump(res,fh,indent=2,default=str)
