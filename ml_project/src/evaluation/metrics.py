"""Unified classification metrics. y_prob is P(ADHD)."""
import numpy as np
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, precision_score,
    recall_score, f1_score, roc_auc_score, average_precision_score, log_loss, brier_score_loss,
    matthews_corrcoef, cohen_kappa_score, confusion_matrix)


def compute_metrics(y_true, y_prob, threshold=0.5):
    y = np.asarray(y_true).astype(int)
    p = np.asarray(y_prob, dtype=float)
    p = np.clip(p, 1e-7, 1-1e-7)
    yhat = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yhat, labels=[0,1]).ravel()
    return {
        'accuracy': accuracy_score(y,yhat),
        'balanced_accuracy': balanced_accuracy_score(y,yhat),
        'precision': precision_score(y,yhat,zero_division=0),
        'recall': recall_score(y,yhat,zero_division=0),
        'specificity': tn/(tn+fp) if (tn+fp)>0 else 0.0,
        'f1': f1_score(y,yhat,zero_division=0),
        'roc_auc': roc_auc_score(y,p),
        'pr_auc': average_precision_score(y,p),
        'log_loss': log_loss(y,p,labels=[0,1]),
        'brier': brier_score_loss(y,p),
        'mcc': matthews_corrcoef(y,yhat),
        'kappa': cohen_kappa_score(y,yhat),
        'npv': tn/(tn+fn) if (tn+fn)>0 else 0.0,
        'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp),
        'threshold':float(threshold),
    }
