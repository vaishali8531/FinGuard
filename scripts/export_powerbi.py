"""Prepare lightweight aggregate exports for the Power BI import workflow."""
import json
from pathlib import Path
import joblib
import pandas as pd
from src.config import DATA_PATH, MODEL_PATH, REPORTS, ROOT, rooted
from src.features.engineering import decision_time_features
from src.models.train import time_split

source=rooted(REPORTS); destination=ROOT/"dashboard"/"powerbi"/"exports"
destination.mkdir(parents=True,exist_ok=True)
types=pd.read_csv(source/"type_summary.csv")
types["fraud_rate"]=types.frauds/types.transactions
types.to_csv(destination/"transactions_by_type.csv",index=False)
steps=pd.read_csv(source/"time_summary.csv")
steps.to_csv(destination/"transactions_by_step.csv",index=False)
fraud=types[["type","frauds","fraud_rate"]].rename(columns={"frauds":"fraudulent_transactions"})
fraud.to_csv(destination/"fraud_by_type.csv",index=False)

validated_reports=ROOT/"reports"/"validated_run"
model_metrics=pd.read_csv(validated_reports/"model_comparison.csv")
model_metrics.to_csv(destination/"model_performance.csv",index=False)
metadata=json.loads(rooted(Path(MODEL_PATH)).with_name("final_model.json").read_text(encoding="utf-8"))
columns=["step","type","amount","oldbalanceOrg","oldbalanceDest","isFraud"]
data=pd.read_parquet(rooted(DATA_PATH),columns=columns)
_,holdout=time_split(data)
model=joblib.load(rooted(MODEL_PATH))
probabilities=model.predict_proba(decision_time_features(holdout))[:,1]
scored=pd.DataFrame({"step":holdout.step.to_numpy(),"type":holdout.type.astype(str).to_numpy(),
    "risk_score":probabilities,"isFraud":holdout.isFraud.to_numpy()})
threshold=float(metadata["threshold"])
scored["high_risk"]=(scored.risk_score>=threshold).astype("int8")
scored["true_positive"]=(scored.high_risk.eq(1)&scored.isFraud.eq(1)).astype("int8")
scored["false_positive"]=(scored.high_risk.eq(1)&scored.isFraud.eq(0)).astype("int8")
risk_summary=scored.groupby(["step","type"],observed=True).agg(
    transaction_count=("isFraud","size"),high_risk_count=("high_risk","sum"),fraud_count=("isFraud","sum"),
    true_positive=("true_positive","sum"),false_positive=("false_positive","sum")).reset_index()
risk_summary["threshold"]=threshold
risk_summary.to_csv(destination/"risk_summary_by_step_type.csv",index=False)
print(f"Power BI aggregate exports written to {destination}")
