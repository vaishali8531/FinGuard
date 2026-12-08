"""Separate decision-time features from explicitly retrospective forensic features."""
import pandas as pd

DECISION_NUMERIC = ["step", "amount", "oldbalanceOrg", "oldbalanceDest", "hour_of_day",
                    "amount_to_sender_balance", "sender_balance_after_expected"]
DECISION_CATEGORICAL = ["type"]
DECISION_FEATURES = DECISION_NUMERIC + DECISION_CATEGORICAL

def decision_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Features known at evaluation time. Excludes post-event balances, labels and flags."""
    required = {"step", "type", "amount", "oldbalanceOrg", "oldbalanceDest"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing decision-time input columns: {sorted(missing)}")
    out = df[["step", "type", "amount", "oldbalanceOrg", "oldbalanceDest"]].copy()
    out["hour_of_day"] = out.step.mod(24)
    out["amount_to_sender_balance"] = out.amount / out.oldbalanceOrg.clip(lower=1.0)
    # Deterministic expectation from information available before processing.
    out["sender_balance_after_expected"] = out.oldbalanceOrg - out.amount
    return out[DECISION_FEATURES]

def retrospective_forensic_features(df: pd.DataFrame) -> pd.DataFrame:
    """Post-event diagnostics for investigation only; never pass to decision-time model."""
    required = {"newbalanceOrig", "newbalanceDest", "oldbalanceOrg", "oldbalanceDest", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing forensic columns: {sorted(missing)}")
    out = pd.DataFrame(index=df.index)
    out["sender_balance_delta_actual"] = df.newbalanceOrig - df.oldbalanceOrg
    out["recipient_balance_delta_actual"] = df.newbalanceDest - df.oldbalanceDest
    out["sender_balance_reconciliation_error"] = df.newbalanceOrig - (df.oldbalanceOrg - df.amount)
    out["recipient_balance_reconciliation_error"] = df.newbalanceDest - (df.oldbalanceDest + df.amount)
    if "isFlaggedFraud" in df:
        out["existing_flag_for_audit"] = df.isFlaggedFraud
    return out

def validate_no_leakage(feature_names):
    forbidden = {"newbalanceOrig", "newbalanceDest", "isFlaggedFraud", "isFraud", "nameOrig", "nameDest"}
    leakage = forbidden.intersection(feature_names)
    if leakage:
        raise ValueError(f"Decision-time feature set contains unavailable/leaky fields: {sorted(leakage)}")
