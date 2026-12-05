"""Build a one-row-per-subject EEG feature table from the original CSV.

Scientific rationale (from dataset_assessment/ and supplied documentation):
  - Class is a SUBJECT-level label repeated over ~8k-43k time points. Rows are not independent.
  - Therefore aggregate each subject's 19-channel time series into scale-invariant features.
  - ID is used ONLY as a group key and is dropped from all model feature sets.
  - Row index is never used.
  - Recording is 128 Hz, 10-20 montage, A1/A2 earlobe reference, visual-attention task.
  - Physical amplitude scale is undocumented => prefer scale-free statistics (log-variance,
    autocorrelation, relative band powers, spectral entropy).
Documentation names T3/T4/T5/T6 correspond to local columns T7/T8/P7/P8 (modern 10-20).
"""
import os, sys, json, time
import numpy as np
import pandas as pd
from scipy import signal, stats

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CSV = os.path.join(ROOT, 'Dataset', 'adhdata.csv')
OUTDIR = os.path.join(ROOT, 'ml_project', 'data', 'interim')
os.makedirs(OUTDIR, exist_ok=True)

COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
FS = 128.0
BANDS = {'delta':(1,4),'theta':(4,8),'alpha':(8,13),'beta':(13,30),'gamma':(30,50)}

dtype = {c:'float64' for c in COLS}; dtype['Class']='string'; dtype['ID']='string'
t0=time.time()
df = pd.read_csv(CSV, dtype=dtype)
print(f'Loaded {len(df):,} rows x {df.shape[1]} cols in {time.time()-t0:.1f}s', flush=True)

records=[]
for sid, g in df.groupby('ID', sort=False, observed=True):
    cls = g['Class'].iloc[0]
    r = {'ID': sid, 'Class': cls, 'n_samples': len(g), 'duration_sec': len(g)/FS}
    for ch in COLS:
        x = g[ch].to_numpy(dtype=float)
        sd = x.std()
        # --- amplitude / scale-free statistics ---
        r[f'{ch}__log_std'] = float(np.log(sd + 1.0))
        r[f'{ch}__log_mad'] = float(np.log(np.median(np.abs(x - np.median(x))) + 1.0))
        r[f'{ch}__skew'] = float(stats.skew(x))
        r[f'{ch}__kurtosis'] = float(stats.kurtosis(x))
        r[f'{ch}__zcr'] = float(np.mean(np.diff(np.sign(x)) != 0))
        # --- temporal dependence ---
        for lag in (1,2,5):
            r[f'{ch}__acf{lag}'] = float(np.corrcoef(x[:-lag], x[lag:])[0,1])
        d = np.diff(x)
        mob = d.std()/(sd + 1e-12)
        dd = np.diff(d)
        com = (dd.std()/(d.std()+1e-12))/mob if mob>0 else 0.0
        r[f'{ch}__hjorth_mobility'] = float(mob)
        r[f'{ch}__hjorth_complexity'] = float(com)
        # --- spectral (Welch PSD at 128 Hz) ---
        f, P = signal.welch(x, fs=FS, nperseg=256, noverlap=128)
        band_p = {}
        for b,(lo,hi) in BANDS.items():
            m = (f>=lo)&(f<hi)
            band_p[b] = float(np.trapezoid(P[m], f[m])) if m.any() else 0.0
        tot = sum(band_p.values()) + 1e-12
        for b in BANDS:
            r[f'{ch}__rel_{b}'] = band_p[b]/tot
        r[f'{ch}__log_total_power'] = float(np.log(tot))
        pn = P/P.sum()
        pn = pn[pn>0]
        r[f'{ch}__spectral_entropy'] = float(-(pn*np.log(pn)).sum()/np.log(len(pn)))
        r[f'{ch}__peak_freq'] = float(f[np.argmax(P)])
        r[f'{ch}__centroid'] = float((f*P).sum()/(P.sum()+1e-12))
    records.append(r)

S = pd.DataFrame(records)
# global channel-averaged versions of each stat (scale-free summary of the montage)
stat_names = sorted({k.split('__')[1] for k in S.columns if '__' in k})
for st in stat_names:
    cc = [f'{ch}__{st}' for ch in COLS if f'{ch}__{st}' in S.columns]
    if len(cc)==len(COLS):
        S[f'GLOBAL__{st}'] = S[cc].mean(axis=1)

path = os.path.join(OUTDIR,'subject_features.csv')
S.to_csv(path,index=False)
meta = {
    'n_subjects': int(len(S)),
    'class_counts': {str(k):int(v) for k,v in S['Class'].value_counts().items()},
    'n_feature_columns': int(len([c for c in S.columns if c not in ('ID','Class','n_samples','duration_sec')])),
    'n_samples_total': int(S['n_samples'].sum()),
    'sampling_rate_hz': FS,
    'channel_alias_map': {'T3':'T7','T4':'T8','T5':'P7','T6':'P8'},
    'elapsed_sec': round(time.time()-t0,1),
    'feature_groups': {
        'primary': [f'{ch}__{st}' for ch in COLS for st in ('log_std','acf1')],
        'compact': [f'{ch}__{st}' for ch in COLS for st in ('log_std','acf1','hjorth_mobility','rel_alpha','spectral_entropy')],
        'rich': [c for c in S.columns if '__' in c],
    }
}
with open(os.path.join(OUTDIR,'subject_feature_metadata.json'),'w',encoding='utf-8') as fh:
    json.dump(meta,fh,indent=2)
print('Saved',path,'shape',S.shape,'in',meta['elapsed_sec'],'s',flush=True)
print('Feature groups:',{k:len(v) for k,v in meta['feature_groups'].items()},flush=True)
