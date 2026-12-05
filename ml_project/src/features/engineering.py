"""Reusable subject-level EEG feature extraction (identical math to build_subject_table.py)."""
import numpy as np, pandas as pd
from scipy import signal, stats
from sklearn.base import BaseEstimator, TransformerMixin

COLS = ['Fp1','Fp2','F3','F4','C3','C4','P3','P4','O1','O2','F7','F8','T7','T8','P7','P8','Fz','Cz','Pz']
FS = 128.0
BANDS = {'delta':(1,4),'theta':(4,8),'alpha':(8,13),'beta':(13,30),'gamma':(30,50)}


def extract_subject_features(raw):
    """raw: DataFrame of consecutive samples for ONE subject with the 19 channel columns."""
    r={}
    for ch in COLS:
        x=raw[ch].to_numpy(dtype=float)
        sd=x.std()
        r[f'{ch}__log_std']=float(np.log(sd+1.0))
        r[f'{ch}__log_mad']=float(np.log(np.median(np.abs(x-np.median(x)))+1.0))
        r[f'{ch}__skew']=float(stats.skew(x))
        r[f'{ch}__kurtosis']=float(stats.kurtosis(x))
        r[f'{ch}__zcr']=float(np.mean(np.diff(np.sign(x))!=0))
        for lag in (1,2,5):
            r[f'{ch}__acf{lag}']=float(np.corrcoef(x[:-lag],x[lag:])[0,1])
        d=np.diff(x); mob=d.std()/(sd+1e-12); dd=np.diff(d)
        r[f'{ch}__hjorth_mobility']=float(mob)
        r[f'{ch}__hjorth_complexity']=float((dd.std()/(d.std()+1e-12))/mob) if mob>0 else 0.0
        f,P=signal.welch(x,fs=FS,nperseg=256,noverlap=128)
        bp={}
        for b,(lo,hi) in BANDS.items():
            m=(f>=lo)&(f<hi); bp[b]=float(np.trapezoid(P[m],f[m])) if m.any() else 0.0
        tot=sum(bp.values())+1e-12
        for b in BANDS: r[f'{ch}__rel_{b}']=bp[b]/tot
        r[f'{ch}__log_total_power']=float(np.log(tot))
        pn=P/P.sum(); pn=pn[pn>0]
        r[f'{ch}__spectral_entropy']=float(-(pn*np.log(pn)).sum()/np.log(len(pn)))
        r[f'{ch}__peak_freq']=float(f[np.argmax(P)])
        r[f'{ch}__centroid']=float((f*P).sum()/(P.sum()+1e-12))
    # sanitize degenerate channels (constant signal => NaN autocorrelation / division)
    r={k:(0.0 if not np.isfinite(v) else float(v)) for k,v in r.items()}
    feat=list(r.keys())
    for st in sorted({k.split('__')[1] for k in feat}):
        cc=[f'{ch}__{st}' for ch in COLS if f'{ch}__{st}' in r]
        if len(cc)==len(COLS): r[f'GLOBAL__{st}']=float(np.mean([r[c] for c in cc]))
    return pd.DataFrame([r])


class SubjectAggregator(BaseEstimator, TransformerMixin):
    """Turn a DataFrame of raw EEG rows for ONE subject into one feature row."""
    def fit(self,X,y=None): return self
    def transform(self,X):
        return extract_subject_features(X).to_numpy()


class RawEEGClassifier(BaseEstimator):
    """Single deployable object: raw EEG rows for one subject -> P(ADHD).

    Wraps the exact same feature extraction used to train the model, followed by
    the fitted subject-level scaler / selector / classifier pipeline.
    """
    def __init__(self, feature_pipeline=None):
        self.feature_pipeline = feature_pipeline
    def fit(self, X, y=None):
        return self
    def predict_proba(self, raw):
        Xs = extract_subject_features(raw)
        return self.feature_pipeline.predict_proba(Xs)
    def predict(self, raw):
        return self.feature_pipeline.predict(extract_subject_features(raw))
