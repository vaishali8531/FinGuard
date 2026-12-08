"""Reproducible time-aware training. No automatic resampling; weights address imbalance."""
import json, logging
import os
from pathlib import Path
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from src.features.engineering import decision_time_features, DECISION_NUMERIC, DECISION_CATEGORICAL, validate_no_leakage
from src.evaluation.metrics import evaluate, threshold_table
from src.config import RANDOM_STATE

LOG = logging.getLogger(__name__)
def build_preprocessor():
    return ColumnTransformer([("numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), DECISION_NUMERIC),
        ("categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=True))]), DECISION_CATEGORICAL)])

def time_split(df, test_fraction=0.2):
    # step is discrete; split at a step boundary and keep complete time blocks together.
    boundary = df.step.quantile(1 - test_fraction)
    train, test = df[df.step < boundary], df[df.step >= boundary]
    if train.empty or test.empty:
        raise ValueError("Time split produced an empty partition; verify step values and dataset size.")
    return train, test

def choose_threshold(y_true, probabilities, thresholds=None):
    """Choose max-F1 threshold on a validation set; never select it on the final holdout."""
    table = threshold_table(y_true, probabilities, thresholds)
    best = table.sort_values(["f1", "precision", "threshold"], ascending=[False, False, False]).iloc[0]
    return float(best.threshold), table


def train_models(df: pd.DataFrame, model_dir="models/validated_run", report_dir="reports/validated_run"):
    if "isFraud" not in df: raise ValueError("Required target column isFraud is missing")
    training_period, test = time_split(df)
    fit_pool, validation = time_split(training_period)
    full_train_rows = len(fit_pool)
    # A deterministic, class-proportional cap keeps tree learners practical on a laptop.
    # The validation period selects models and thresholds. The later test period remains untouched.
    max_train_rows = int(os.getenv("FINGUARD_MAX_TRAIN_ROWS", "100000"))
    if len(fit_pool) > max_train_rows:
        train, _ = train_test_split(fit_pool, train_size=max_train_rows, random_state=RANDOM_STATE,
                                    stratify=fit_pool.isFraud)
        train = train.sort_values("step")
    else:
        train = fit_pool
    X_train = decision_time_features(train)
    X_validation = decision_time_features(validation)
    X_test = decision_time_features(test)
    validate_no_leakage(X_train.columns)
    y_train = train.isFraud.astype(int)
    y_validation = validation.isFraud.astype(int)
    y_test = test.isFraud.astype(int)
    candidates = {"logistic_regression": LogisticRegression(class_weight="balanced", max_iter=300, random_state=RANDOM_STATE),
        "decision_tree": DecisionTreeClassifier(class_weight="balanced", max_depth=12, random_state=RANDOM_STATE),
        "random_forest": RandomForestClassifier(class_weight="balanced_subsample", n_estimators=60, max_depth=16, min_samples_leaf=2, n_jobs=-1, random_state=RANDOM_STATE)}
    try:
        from xgboost import XGBClassifier
        ratio = max(1.0, float((y_train == 0).sum()) / max(1, int((y_train == 1).sum())))
        candidates["xgboost"] = XGBClassifier(n_estimators=150, max_depth=5, learning_rate=0.08,
            subsample=0.85, colsample_bytree=0.85, scale_pos_weight=ratio, eval_metric="aucpr",
            random_state=RANDOM_STATE, n_jobs=-1)
    except ImportError: LOG.warning("XGBoost unavailable; skipping that candidate")
    model_dir, report_dir = Path(model_dir), Path(report_dir)
    model_dir.mkdir(parents=True, exist_ok=True); report_dir.mkdir(parents=True, exist_ok=True)
    results, fitted = [], {}
    for name, estimator in candidates.items():
        pipeline = Pipeline([("preprocess", build_preprocessor()), ("classifier", estimator)])
        pipeline.fit(X_train, y_train)
        validation_probs = pipeline.predict_proba(X_validation)[:, 1]
        selected_threshold, validation_thresholds = choose_threshold(y_validation, validation_probs)
        validation_thresholds.to_csv(report_dir / f"{name}_validation_thresholds.csv", index=False)
        validation_metrics = evaluate(y_validation, validation_probs, selected_threshold)
        test_probs = pipeline.predict_proba(X_test)[:, 1]
        test_metrics = evaluate(y_test, test_probs, selected_threshold)
        threshold_table(y_test, test_probs).to_csv(report_dir / f"{name}_holdout_thresholds.csv", index=False)
        result = {"model": name, "train_rows": len(train), "available_train_rows": full_train_rows,
                  "validation_rows": len(validation), "test_rows": len(test),
                  "selection_basis": "validation PR-AUC", "validation_pr_auc": validation_metrics["pr_auc"],
                  "validation_threshold": selected_threshold, "validation_f1": validation_metrics["f1"],
                  "threshold": selected_threshold, **test_metrics}
        joblib.dump(pipeline, model_dir / f"{name}.joblib")
        results.append(result); fitted[name] = pipeline
    table = pd.DataFrame(results).sort_values(["validation_pr_auc", "validation_f1"], ascending=False, na_position="last")
    table.to_csv(report_dir / "model_comparison.csv", index=False)
    winner = str(table.iloc[0].model)
    joblib.dump(fitted[winner], model_dir / "final_model.joblib")
    winner_threshold = float(table.iloc[0].validation_threshold)
    (model_dir / "final_model.json").write_text(json.dumps({"model": winner, "features": X_train.columns.tolist(),
        "target": "isFraud", "fit_train_rows": len(train), "available_fit_rows": full_train_rows,
        "validation_rows": len(validation), "holdout_rows": len(test),
        "split": "chronological: fit < validation < holdout by step",
        "selection": "validation PR-AUC", "threshold_selection": "max F1 on validation",
        "threshold": winner_threshold}, indent=2), encoding="utf-8")
    return table
