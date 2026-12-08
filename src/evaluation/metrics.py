import numpy as np
import pandas as pd
from sklearn.metrics import (precision_score, recall_score, f1_score, roc_auc_score,
    average_precision_score, confusion_matrix, roc_curve)

def evaluate(y_true, probabilities, threshold: float = 0.5) -> dict:
    pred = (np.asarray(probabilities) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {"threshold": float(threshold), "precision": float(precision_score(y_true, pred, zero_division=0)),
            "recall": float(recall_score(y_true, pred, zero_division=0)),
            "f1": float(f1_score(y_true, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_true, probabilities)) if len(np.unique(y_true)) > 1 else None,
            "pr_auc": float(average_precision_score(y_true, probabilities)) if len(np.unique(y_true)) > 1 else None,
            "false_positive_rate": float(fp / (fp + tn)) if fp + tn else 0.0,
            "false_negative_rate": float(fn / (fn + tp)) if fn + tp else 0.0,
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}

def threshold_table(y_true, probabilities, thresholds=None) -> pd.DataFrame:
    thresholds = thresholds if thresholds is not None else np.linspace(0.05, 0.95, 19)
    return pd.DataFrame([evaluate(y_true, probabilities, float(t)) for t in thresholds])
