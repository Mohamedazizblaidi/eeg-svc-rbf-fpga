"""Pass 2: within-subject structure, repetition, row ordering, value-frequency structure."""
import os, json, numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))
COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
dtype = {c:'float32' for c in COLS}; dtype['Class']='string'; dtype['ID']='string'
df = pd.read_csv(CSV, dtype=dtype)

res = {}
# Is data sorted/grouped by ID?
id_series = df['ID']
changes = int((id_series != id_series.shift()).sum())
res['n_id_blocks_in_file'] = changes
res['n_unique_ids'] = int(id_series.nunique())

# class order and ID first appearance order
first_idx = id_series.drop_duplicates().index
res['first_appearance_ids'] = list(id_series.iloc[first_idx[:15]])
res['n_class_blocks'] = int((df['Class'] != df['Class'].shift()).sum())

# Per-ID: rows, unique feature-rows, max repeat of a feature row, unique classes
g = df.groupby('ID', sort=False)
per = g.agg(n_rows=('ID','size'),
            n_unique_frows=('ID', lambda s: len(s)),  # placeholder replaced below
            )
# unique feature rows per ID via drop_duplicates on [ID]+COLS
uniq = df.drop_duplicates(subset=['ID']+COLS)
uniq_counts = uniq.groupby('ID', sort=False).size().rename('n_unique_frows')
per = per[['n_rows']].join(uniq_counts)
per['repeat_factor'] = per['n_rows'] / per['n_unique_frows']
res['per_id_unique_frows_stats'] = {
    'min': float(per['n_unique_frows'].min()),
    'median': float(per['n_unique_frows'].median()),
    'max': float(per['n_unique_frows'].max()),
    'mean': float(per['n_unique_frows'].mean()),
}
res['per_id_repeat_factor_stats'] = {
    'min': float(per['repeat_factor'].min()),
    'median': float(per['repeat_factor'].median()),
    'max': float(per['repeat_factor'].max()),
    'mean': float(per['repeat_factor'].mean()),
}
per.to_csv(os.path.join(OUT,'tables','per_id_unique_rows.csv'))

# Global unique feature vectors (ignoring ID and Class)
uv = df.drop_duplicates(subset=COLS)
res['n_global_unique_feature_vectors'] = int(len(uv))
res['global_repeat_factor'] = float(len(df)/len(uv))

# Count multiplicity of each unique feature vector
vc = df.groupby(COLS, sort=False).size()
res['feature_vector_multiplicity_stats'] = {
    'min': int(vc.min()), 'median': float(vc.median()),
    'mean': float(vc.mean()), 'max': int(vc.max()),
    'pct_vectors_appearing_once': float((vc==1).mean()*100),
}
vc_desc = vc.sort_values(ascending=False).head(20).reset_index()
vc_desc.columns = COLS + ['count']
vc_desc.to_csv(os.path.join(OUT,'tables','top_repeated_feature_vectors.csv'), index=False)

# Value frequency structure for Fp1: are counts multiples of a base integer?
vcounts = df['Fp1'].value_counts().sort_index()
res['fp1_n_unique_values'] = int(len(vcounts))
res['fp1_value_count_stats'] = {
    'min': int(vcounts.min()), 'max': int(vcounts.max()),
    'median': float(vcounts.median()),
}
# gcd of counts -> detect common multiplier
import math
g_ = 0
for c in vcounts.values[:500]:
    g_ = math.gcd(g_, int(c))
res['fp1_gcd_of_value_counts_first500'] = int(g_)
res['fp1_top_values'] = {str(k):int(v) for k,v in df['Fp1'].value_counts().head(10).items()}

# Rows per ID vs class table
idc = df.groupby('ID')['Class'].agg(lambda s: s.mode()[0])
counts = df.groupby('ID').size()
tab = pd.DataFrame({'class':idc,'n_rows':counts}).sort_values('n_rows')
res['subject_class_counts'] = tab['class'].value_counts().to_dict()
res['subject_row_counts_by_class'] = {
    str(c): {'min':int(sub.min()),'median':float(sub.median()),'max':int(sub.max()),'n':int(len(sub))}
    for c,sub in tab.groupby('class')['n_rows']
}
tab.to_csv(os.path.join(OUT,'tables','subject_class_rowcounts.csv'))

# Per-ID mean correlation with class: distance between class centroids (descriptive, not model)
means = df.groupby('Class')[COLS].mean()
res['class_mean_abs_diff'] = {c: float(abs(means.loc['ADHD',c]-means.loc['Control',c])) for c in COLS}
res['class_mean_diff_relative_to_sd'] = {
    c: float(abs(means.loc['ADHD',c]-means.loc['Control',c])/df[c].std()) for c in COLS
}

print(json.dumps({k:v for k,v in res.items() if k!='fp1_top_values'}, indent=2, default=str))
with open(os.path.join(OUT,'profile_pass2.json'),'w',encoding='utf-8') as fh:
    json.dump(res, fh, indent=2, default=str)
