"""Full in-memory profile of the EEG ADHD CSV using memory-efficient dtypes."""
import os, json, numpy as np, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, 'Dataset', 'adhdata.csv')
OUT = os.path.dirname(os.path.abspath(__file__))

COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
dtype = {c: 'float32' for c in COLS}
dtype['Class'] = 'string'
dtype['ID'] = 'string'

print('Loading...', flush=True)
df = pd.read_csv(CSV, dtype=dtype)
print('Loaded shape:', df.shape, flush=True)

n = len(df)
summary = {
    'file_bytes': os.path.getsize(CSV),
    'n_rows': n,
    'n_cols': df.shape[1],
    'columns': list(df.columns),
    'dtypes': {c: str(df[c].dtype) for c in df.columns},
}

# Class distribution
cls = df['Class'].fillna('<MISSING>').value_counts(dropna=False)
summary['class_counts'] = {str(k): int(v) for k,v in cls.items()}
summary['class_pct'] = {str(k): round(100*v/n,3) for k,v in cls.items()}

# IDs
ids = df['ID'].fillna('<MISSING>')
summary['n_unique_ids'] = int(ids.nunique())
id_counts = ids.value_counts()
summary['id_count_stats'] = {
    'min': int(id_counts.min()), 'max': int(id_counts.max()),
    'mean': float(id_counts.mean()), 'median': float(id_counts.median()),
    'std': float(id_counts.std()),
}
summary['n_ids_single_row'] = int((id_counts == 1).sum())
summary['n_ids_gt1'] = int((id_counts > 1).sum())
# ID -> class mapping
idclass = pd.crosstab(ids, df['Class'].fillna('<MISSING>'))
multi = idclass[(idclass > 0).sum(axis=1) > 1]
summary['n_ids_with_multiple_classes'] = int(len(multi))
summary['ids_with_multiple_classes'] = {
    str(idx): {str(c): int(r[c]) for c in idclass.columns if r[c] > 0}
    for idx, r in multi.iterrows()
}
# rows per (ID,Class)
grp = df.groupby([ids, df['Class'].fillna('<MISSING>')], dropna=False).size()
summary['n_unique_id_class_groups'] = int(len(grp))
# ID prefix pattern
summary['id_prefix_counts'] = {str(k): int(v) for k,v in ids.str.extract(r'([A-Za-z]+)')[0].value_counts().items()}
summary['id_sample_first20'] = list(ids.unique()[:20])

# Missingness
miss = df.isna().sum()
summary['missing_per_col'] = {c: int(miss[c]) for c in df.columns}
summary['rows_with_any_missing'] = int(df.isna().any(axis=1).sum())

# Numeric stats and integer-likeness
num = {}
for c in COLS:
    s = df[c]
    sv = s.dropna()
    num[c] = {
        'n': int(sv.size),
        'min': float(sv.min()), 'max': float(sv.max()),
        'mean': float(sv.mean()), 'std': float(sv.std()),
        'median': float(sv.median()),
        'n_unique': int(sv.nunique()),
        'n_zero': int((sv == 0).sum()),
        'n_negative': int((sv < 0).sum()),
        'pct_integer_valued': float((sv == np.round(sv)).mean()*100),
        'q01': float(sv.quantile(0.01)), 'q05': float(sv.quantile(0.05)),
        'q25': float(sv.quantile(0.25)), 'q75': float(sv.quantile(0.75)),
        'q95': float(sv.quantile(0.95)), 'q99': float(sv.quantile(0.99)),
        'skew': float(sv.skew()), 'kurtosis': float(sv.kurtosis()),
    }
summary['numeric'] = num

# Duplicates
dup_full = int(df.duplicated(keep='first').sum())
dup_feat = int(df.duplicated(subset=COLS, keep='first').sum())
summary['duplicates'] = {
    'full_row_dupes_excluding_first': dup_full,
    'feature_only_dupes_excluding_first': dup_feat,
    'pct_full_dupes': round(100*dup_full/n,3),
}

# Feature correlation matrix (on a sample if large)
samp = df[COLS].sample(n=min(200000, n), random_state=42)
corr = samp.corr()
summary['corr_available'] = True
corr.to_csv(os.path.join(OUT, 'tables', 'feature_correlation.csv'))

# Class-conditional means
cm = df.groupby(df['Class'].fillna('<MISSING>'))[COLS].mean()
cm.to_csv(os.path.join(OUT, 'tables', 'class_conditional_means.csv'))

# Per-ID mean of features (for subject-level view) saved for later
idmeans = df.groupby(ids)[COLS].mean()
idmeans.to_csv(os.path.join(OUT, 'tables', 'per_id_feature_means.csv'))

# Save rows-per-ID and class table
idcounts_df = id_counts.rename('n_rows').to_frame()
idcounts_df['n_classes'] = idclass.gt(0).sum(axis=1)
idcounts_df.to_csv(os.path.join(OUT, 'tables', 'id_row_counts.csv'))

with open(os.path.join(OUT, 'profile_full.json'), 'w', encoding='utf-8') as fh:
    json.dump(summary, fh, indent=2, default=str)

print('--- SUMMARY ---')
print('classes:', summary['class_counts'])
print('unique IDs:', summary['n_unique_ids'], '| single-row IDs:', summary['n_ids_single_row'])
print('IDs with >1 class:', summary['n_ids_with_multiple_classes'])
print('missing per col:', summary['missing_per_col'])
print('rows any missing:', summary['rows_with_any_missing'])
print('full dupes:', dup_full, '| feature dupes:', dup_feat)
print('id prefix counts:', summary['id_prefix_counts'])
print('id count stats:', summary['id_count_stats'])
print('DONE', flush=True)
