"""Pass 3: ID-code leakage, ICC / subject structure, subject-level aggregates."""
import os, json, re, numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))
COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
dtype = {c:'float32' for c in COLS}; dtype['Class']='string'; dtype['ID']='string'
df = pd.read_csv(CSV, dtype=dtype)
res = {}

# ---- ID code vs class ----
subj = df.groupby('ID').agg(cls=('Class','first'), n=('ID','size')).reset_index()
subj['id_num'] = subj['ID'].str.extract(r'(\d+)').astype(int)
subj['suffix'] = subj['ID'].str.replace(r'\d+','',regex=True)
subj['last_char'] = subj['ID'].str[-1]
res['id_suffix_by_class'] = {
    str(c): {str(s):int(n) for s,n in subj[subj.cls==c]['suffix'].value_counts().items()}
    for c in subj.cls.unique()
}
res['id_lastchar_by_class'] = {
    str(c): {str(s):int(n) for s,n in subj[subj.cls==c]['last_char'].value_counts().items()}
    for c in subj.cls.unique()
}
res['id_num_range_by_class'] = {
    str(c): {'min':int(g.id_num.min()),'max':int(g.id_num.max()),
             'median':float(g.id_num.median()),'n':int(len(g))}
    for c,g in subj.groupby('cls')
}
# cross-tab last char vs class
ct = pd.crosstab(subj['last_char'], subj['cls'])
ct.to_csv(os.path.join(OUT,'tables','id_lastchar_vs_class.csv'))
subj.to_csv(os.path.join(OUT,'tables','subject_table.csv'), index=False)

# ---- ICC(1): between-subject variance share (one-way random effects) ----
icc = {}
grand = df[COLS].mean()
for c in COLS:
    gb = df.groupby('ID')[c].mean()
    n_bar = df.groupby('ID').size().mean()
    k = df['ID'].nunique()
    ms_between = ((gb - grand[c])**2 * df.groupby('ID').size()).sum() / (k-1)
    # within-group SS: sum over groups of dev^2 from group mean, / (N-k)
    ss_w = 0.0
    for _, g in df.groupby('ID')[c]:
        ss_w += ((g - g.mean())**2).sum()
    ms_within = ss_w / (len(df) - k)
    icc[c] = float(max(0.0, (ms_between - ms_within) / (ms_between + (n_bar-1)*ms_within)))
res['icc1_by_feature'] = icc
res['icc1_summary'] = {
    'min': float(min(icc.values())), 'median': float(np.median(list(icc.values()))),
    'max': float(max(icc.values())), 'mean': float(np.mean(list(icc.values())))
}

# ---- Subject-level aggregates and class separation (descriptive only) ----
agg = df.groupby('ID')[COLS].agg(['mean','std','median'])
agg.columns = [f'{a}__{b}' for a,b in agg.columns]
agg = agg.join(subj.set_index('ID')[['cls']])
agg.to_csv(os.path.join(OUT,'tables','subject_level_aggregates.csv'))
m = agg.groupby('cls').mean(numeric_only=True)
res['subject_mean_by_class'] = {
    str(c): {f: float(m.loc[c, f'{f}__mean']) for f in COLS} for c in m.index
}
# Cohen's d per feature at subject level (mean of subject means)
sm = agg.groupby('cls')[ [f'{f}__mean' for f in COLS] ].mean()
ss = agg.groupby('cls')[ [f'{f}__mean' for f in COLS] ].std()
d = {}
for f in COLS:
    col=f'{f}__mean'
    pooled = np.sqrt((ss.loc['ADHD',col]**2 + ss.loc['Control',col]**2)/2)
    d[f] = float((sm.loc['ADHD',col]-sm.loc['Control',col])/pooled) if pooled>0 else None
res['subject_level_cohens_d'] = d
res['subject_level_cohens_d_summary'] = {
    'min': float(min(v for v in d.values() if v is not None)),
    'median': float(np.median([v for v in d.values() if v is not None])),
    'max': float(max(v for v in d.values() if v is not None)),
    'mean_abs': float(np.mean([abs(v) for v in d.values() if v is not None])),
}

# ---- Row autocorrelation within subject (lag-1) for first 10 subjects ----
ac = {}
for sid, g in list(df.groupby('ID', sort=False))[:10]:
    v = g['Fp1'].to_numpy(dtype=float)
    ac[str(sid)] = float(np.corrcoef(v[:-1], v[1:])[0,1])
res['lag1_autocorr_Fp1_first10_subjects'] = ac

print(json.dumps(res, indent=2, default=str))
with open(os.path.join(OUT,'profile_pass3.json'),'w',encoding='utf-8') as fh:
    json.dump(res, fh, indent=2, default=str)
