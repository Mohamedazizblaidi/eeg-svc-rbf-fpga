"""Pass 4: value grid, subject-level shape stats, ID-number leakage, block-boundary continuity."""
import os, json, numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))
COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
dtype = {c:'float32' for c in COLS}; dtype['Class']='string'; dtype['ID']='string'
df = pd.read_csv(CSV, dtype=dtype)
res = {}

# --- value grid for Fp1 ---
u = np.sort(df['Fp1'].unique())
diffs = np.diff(u)
res['fp1_grid'] = {
    'n_levels': int(len(u)),
    'min': float(u[0]), 'max': float(u[-1]),
    'diff_min': float(diffs.min()), 'diff_max': float(diffs.max()),
    'diff_median': float(np.median(diffs)),
    'pct_diffs_near_35_7': float((np.abs(diffs-35.71)<1.5).mean()*100),
    'first_15_levels': [float(x) for x in u[:15]],
    'last_15_levels': [float(x) for x in u[-15:]],
}

# --- subject-level shape statistics ---
rows=[]
for sid, g in df.groupby('ID', sort=False):
    r = {'ID':sid, 'class':g['Class'].iloc[0], 'n':len(g)}
    for c in ['Fp1','Cz','O2']:
        v = g[c].to_numpy(dtype=float)
        r[f'{c}_mean']=v.mean(); r[f'{c}_std']=v.std()
        r[f'{c}_skew']=pd.Series(v).skew()
        r[f'{c}_lag1']=float(np.corrcoef(v[:-1],v[1:])[0,1])
    rows.append(r)
st = pd.DataFrame(rows)
st.to_csv(os.path.join(OUT,'tables','subject_shape_stats.csv'), index=False)
eff={}
for col in [c for c in st.columns if c not in ('ID','class','n')]:
    a=st.loc[st['class']=='ADHD',col]; b=st.loc[st['class']=='Control',col]
    pooled=np.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
    eff[col]={'ADHD_mean':float(a.mean()),'Control_mean':float(b.mean()),
              'cohens_d':float((a.mean()-b.mean())/pooled) if pooled>0 else None}
res['subject_shape_effects']=eff

# --- ID numeric vs class: threshold structure ---
subj = df.groupby('ID').agg(cls=('Class','first')).reset_index()
subj['num']=subj['ID'].str.extract(r'(\d+)').astype(int)
res['id_num_class_xtab_bins']={
    str(lo): {'ADHD':int(((subj.num>=lo)&(subj.num<lo+25)&(subj.cls=='ADHD')).sum()),
              'Control':int(((subj.num>=lo)&(subj.num<lo+25)&(subj.cls=='Control')).sum())}
    for lo in range(1,326,25)
}
# p-suffix vs class
subj['p']=subj['ID'].str.endswith('p')
res['p_suffix_xtab']={
    str(c): {'p':int(((subj.cls==c)&subj.p).sum()),'no_p':int(((subj.cls==c)&~subj.p).sum())}
    for c in ['ADHD','Control']
}

# --- block boundary continuity: compare lag1 corr at subject boundaries vs within ---
ids=df['ID'].to_numpy()
f1=df['Fp1'].to_numpy(dtype=float)
bound_idx=np.where(ids[1:]!=ids[:-1])[0]
within_corr=[]; bound_corr=[]
rng=np.random.default_rng(0)
for i in rng.choice(np.arange(len(f1)-1), size=20000, replace=False):
    if ids[i]==ids[i+1]: within_corr.append(np.corrcoef(f1[i-50:i+1],f1[i:i+51])[0,1] if i>=50 else np.nan)
for i in rng.choice(bound_idx, size=min(100,len(bound_idx)), replace=False):
    bound_corr.append(np.corrcoef(f1[i-50:i+1],f1[i+1:i+52])[0,1])
res['boundary_vs_within_segment_corr']={
    'within_mean':float(np.nanmean(within_corr)), 'within_median':float(np.nanmedian(within_corr)),
    'boundary_mean':float(np.nanmean(bound_corr)), 'boundary_median':float(np.nanmedian(bound_corr)),
    'n_boundaries':int(len(bound_idx)),
}

print(json.dumps(res, indent=2, default=str))
with open(os.path.join(OUT,'profile_pass4.json'),'w',encoding='utf-8') as fh:
    json.dump(res,fh,indent=2,default=str)
