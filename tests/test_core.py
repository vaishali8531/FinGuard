import pandas as pd
import pytest
import joblib
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from src.data.ingestion import validate_columns, REQUIRED_COLUMNS
from src.features.engineering import decision_time_features, retrospective_forensic_features, validate_no_leakage
from src.evaluation.metrics import evaluate
from src.models.train import build_preprocessor, choose_threshold

def sample():
    return pd.DataFrame({"step":[1,2],"type":["PAYMENT","TRANSFER"],"amount":[5.,20.],
      "oldbalanceOrg":[10.,30.],"newbalanceOrig":[5.,10.],"oldbalanceDest":[2.,0.],
      "newbalanceDest":[7.,20.],"isFraud":[0,1],"isFlaggedFraud":[0,0],"nameOrig":["a","b"],"nameDest":["c","d"]})

def test_column_validation():
    validate_columns(REQUIRED_COLUMNS)
    with pytest.raises(ValueError, match="missing"):
        validate_columns(["step"])

def test_decision_features_exclude_post_event_fields():
    x=decision_time_features(sample())
    assert len(x)==2
    validate_no_leakage(x.columns)
    assert "newbalanceOrig" not in x and "isFlaggedFraud" not in x

def test_forensic_features_are_separate():
    x=retrospective_forensic_features(sample())
    assert "sender_balance_reconciliation_error" in x
    assert "existing_flag_for_audit" in x

def test_leakage_guard_rejects_forbidden_columns():
    with pytest.raises(ValueError, match="leaky"):
        validate_no_leakage(["amount","newbalanceDest"])

def test_evaluation_metrics_are_defined():
    result=evaluate([0,0,1,1],[0.1,0.7,0.4,0.9],0.5)
    assert result["tp"]==1 and result["fp"]==1 and result["fn"]==1
    assert result["precision"]==0.5 and result["recall"]==0.5

def test_threshold_is_selected_from_validation_candidates():
    threshold, table = choose_threshold([0,0,1,1],[0.05,0.3,0.6,0.9])
    assert threshold in table.threshold.tolist()
    selected = table.loc[table.threshold.eq(threshold)].iloc[0]
    assert selected.f1 == table.f1.max()

def test_missing_decision_time_input_is_rejected():
    with pytest.raises(ValueError, match="Missing decision-time"):
        decision_time_features(pd.DataFrame({"amount":[10.0]}))

def test_preprocessing_model_round_trip(tmp_path):
    frame=pd.concat([sample(),sample()],ignore_index=True)
    x=decision_time_features(frame); y=[0,1,0,1]
    model=Pipeline([("preprocess",build_preprocessor()),("classifier",DecisionTreeClassifier(random_state=42))])
    model.fit(x,y)
    path=tmp_path/"risk_model.joblib"; joblib.dump(model,path)
    loaded=joblib.load(path)
    assert loaded.predict_proba(x).shape==(4,2)
