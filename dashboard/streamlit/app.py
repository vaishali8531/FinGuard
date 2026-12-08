from pathlib import Path
import json
import joblib
import pandas as pd
import streamlit as st
from src.config import DATA_PATH, MODEL_PATH, rooted
from src.features.engineering import decision_time_features

st.set_page_config(page_title="FinGuard | Transaction Intelligence", page_icon="🛡️", layout="wide")
st.title("🛡️ FinGuard")
st.caption("Financial transaction analytics and fraud intelligence · PaySim is synthetic; this is not a production banking system.")
page = st.sidebar.radio("Navigate", ["Overview", "Transaction Analytics", "Fraud Insights", "Model Performance", "Risk Prediction", "Explainability"])

@st.cache_data(show_spinner="Loading prepared analytics data…")
def load_data():
    path=rooted(DATA_PATH)
    # Analytics pages need only these fields; avoid loading account identifiers and post-event balances.
    return pd.read_parquet(path,columns=["step","type","amount","isFraud"]) if path.exists() else None

df=load_data()
if page == "Overview":
    st.header("Overview")
    st.write("FinGuard turns PaySim transaction records into reproducible analytics and leakage-aware fraud model experiments.")
    st.info("PaySim is simulated mobile-money data. Results cannot validate real banking performance.")
    if df is None: st.warning(f"Processed dataset not found at `{DATA_PATH}`. Run `python -m scripts.ingest` after placing the CSV in `data/raw/`.")
    else:
        a,b,c,d=st.columns(4)
        a.metric("Transactions",f"{len(df):,}"); b.metric("Transaction value",f"{df.amount.sum():,.0f}")
        c.metric("Fraud labels",f"{int(df.isFraud.sum()):,}"); d.metric("Fraud rate",f"{df.isFraud.mean():.3%}")
        st.caption("Metrics shown are computed from the locally supplied dataset.")
elif page in ("Transaction Analytics","Fraud Insights"):
    st.header(page)
    if df is None: st.warning("Run the ingestion pipeline first to create the processed Parquet file.")
    else:
        types=st.multiselect("Transaction type", sorted(df.type.astype(str).unique()), default=sorted(df.type.astype(str).unique()))
        view=df[df.type.astype(str).isin(types)]
        if page == "Transaction Analytics":
            by_step=view.groupby("step",as_index=False).agg(transactions=("amount","size"),value=("amount","sum"))
            st.line_chart(by_step.set_index("step")["transactions"], use_container_width=True)
            sample=view.sample(min(50000,len(view)),random_state=42)
            st.bar_chart(sample.groupby("type",observed=True).amount.median(), use_container_width=True)
        else:
            by_type=view.groupby("type",observed=True,as_index=False).agg(transactions=("amount","size"),fraud=("isFraud","sum"),fraud_value=("amount",lambda s: float(s[view.loc[s.index,"isFraud"].eq(1)].sum())))
            by_type["fraud_rate"]=by_type.fraud/by_type.transactions
            st.bar_chart(by_type.set_index("type")["fraud_rate"],use_container_width=True)
            st.dataframe(by_type,use_container_width=True)
elif page == "Model Performance":
    st.header(page); path=rooted(Path("reports/validated_run/model_comparison.csv"))
    if path.exists(): st.dataframe(pd.read_csv(path),use_container_width=True)
    else: st.info("No model metrics exist yet. Train on the real PaySim dataset with `python -m scripts.train`.")
elif page == "Risk Prediction":
    st.header("Decision-time risk prediction")
    st.caption("Only transaction-time fields are accepted. Post-event balances and existing fraud flags are excluded.")
    with st.form("risk_input"):
        typ=st.selectbox("Transaction type",["PAYMENT","TRANSFER","CASH_OUT","DEBIT","CASH_IN"])
        amount=st.number_input("Transaction amount",min_value=0.0,value=1000.0)
        sender=st.number_input("Sender balance before transaction",min_value=0.0,value=5000.0)
        recipient=st.number_input("Recipient balance before transaction",min_value=0.0,value=0.0)
        step=st.number_input("Simulated step",min_value=0,value=1)
        explain_local=st.checkbox("Calculate local SHAP explanation",value=False)
        submitted=st.form_submit_button("Estimate risk")
    model_path=rooted(MODEL_PATH)
    if submitted:
        if amount > sender: st.warning("Amount exceeds the entered sender balance; prediction is still exploratory.")
        if not model_path.exists(): st.error("Saved model unavailable. Train it on PaySim first.")
        else:
            model=joblib.load(model_path)
            row=pd.DataFrame([{"step":step,"type":typ,"amount":amount,"oldbalanceOrg":sender,"oldbalanceDest":recipient}])
            probability=float(model.predict_proba(decision_time_features(row))[:,1][0])
            st.metric("Model score",f"{probability:.1%}")
            st.write("High score" if probability>=0.5 else "Lower score", "(threshold currently 0.50)")
            if explain_local:
                try:
                    import shap
                    prep=model.named_steps["preprocess"]; classifier=model.named_steps["classifier"]
                    transformed=prep.transform(decision_time_features(row))
                    if hasattr(transformed,"toarray"): transformed=transformed.toarray()
                    explanation=shap.TreeExplainer(classifier)(transformed,check_additivity=False)
                    values=explanation.values
                    if values.ndim==3: values=values[0,:,1]
                    else: values=values[0]
                    contributions=pd.Series(values,index=prep.get_feature_names_out()).sort_values()
                    st.caption("Largest feature contributions for this score (SHAP; positive raises the model output).")
                    st.bar_chart(pd.concat([contributions.head(4),contributions.tail(4)]))
                except Exception:
                    st.caption("Per-transaction SHAP detail is unavailable for this model/runtime.")
elif page == "Explainability":
    st.header(page)
    p=rooted(Path("reports/validated_run/shap_summary.png"))
    if p.exists(): st.image(str(p),caption="SHAP summary on sampled held-out transactions")
    else: st.info("SHAP artifacts are generated only after training on the supplied dataset; no placeholder explanations are shown.")
