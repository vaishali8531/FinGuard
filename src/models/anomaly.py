from pathlib import Path
import joblib
import pandas as pd
import json
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import precision_score, recall_score, f1_score
from src.features.engineering import decision_time_features, DECISION_NUMERIC

def fit_isolation_forest(df: pd.DataFrame, output="models/saved_models/isolation_forest.joblib", sample_size=200_000):
    features = decision_time_features(df)
    X = features[DECISION_NUMERIC]
    # Random sample is split before fitting. Labels are held aside and used only in audit metrics.
    sample = X.sample(min(sample_size, len(X)), random_state=42)
    split = max(1, int(len(sample) * 0.8))
    fit_x, audit_x = sample.iloc[:split], sample.iloc[split:]
    model = make_pipeline(StandardScaler(), IsolationForest(contamination="auto", n_estimators=100, random_state=42, n_jobs=-1))
    model.fit(fit_x)
    pred = (model.predict(audit_x) == -1).astype(int)
    result = {"fit_rows": len(fit_x), "audit_rows": len(audit_x), "anomaly_count": int(pred.sum()),
              "anomaly_fraction": float(pred.mean()), "audit_scope": "random holdout sample across simulated steps",
              "interpretation": "Anomalies are not confirmed fraud."}
    if "isFraud" in df:
        labels = df.loc[audit_x.index, "isFraud"]
        result.update({"retrospective_precision": float(precision_score(labels, pred, zero_division=0)),
                       "retrospective_recall": float(recall_score(labels, pred, zero_division=0)),
                       "retrospective_f1": float(f1_score(labels, pred, zero_division=0))})
    Path(output).parent.mkdir(parents=True, exist_ok=True); joblib.dump(model, output)
    audit_output = pd.DataFrame({"row_index": audit_x.index, "is_anomaly": pred.astype(int)})
    if "isFraud" in df:
        audit_output["isFraud"] = df.loc[audit_x.index, "isFraud"].to_numpy()
    return result, audit_output
