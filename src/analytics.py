"""Actual-data analytics and report generation."""
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import mannwhitneyu

def analyze(df: pd.DataFrame, outdir="reports/outputs"):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    fraud = df[df.isFraud == 1]; legit = df[df.isFraud == 0]
    summary = {"rows": len(df), "transaction_value": float(df.amount.sum()), "fraud_count": len(fraud),
       "fraud_rate": float(df.isFraud.mean()), "average_amount": float(df.amount.mean()),
       "amount_median": float(df.amount.median()), "amount_std": float(df.amount.std()),
       "fraud_by_type": {str(k): int(v) for k,v in fraud.type.value_counts().items()},
       "transactions_by_type": {str(k): int(v) for k,v in df.type.value_counts().items()},
       "synthetic_data_notice": "PaySim simulated data; findings do not establish real banking performance."}
    if len(fraud) and len(legit):
        stat, p = mannwhitneyu(fraud.amount, legit.amount, alternative="two-sided")
        summary["amount_mann_whitney"] = {"statistic": float(stat), "p_value": float(p),
            "p_value_note": "underflowed to 0.0 in floating point" if p == 0 else None,
            "test": "two-sided Mann–Whitney U"}
    (out / "analytics_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    df.groupby("type", observed=True).agg(transactions=("amount","size"), value=("amount","sum"), frauds=("isFraud","sum")).reset_index().to_csv(out / "type_summary.csv", index=False)
    df.groupby("step").agg(transactions=("amount","size"), value=("amount","sum"), frauds=("isFraud","sum")).reset_index().to_csv(out / "time_summary.csv", index=False)
    df.select_dtypes(include="number").corr().to_csv(out / "numeric_correlations.csv")
    fraud_type = df.groupby(["type", "isFraud"], observed=True).size().unstack(fill_value=0)
    ax = fraud_type.plot(kind="bar", figsize=(9,5), color=["#4c78a8", "#e45756"])
    ax.set_title("Transactions by type and label"); ax.set_xlabel("Transaction type"); ax.set_ylabel("Transactions")
    ax.figure.tight_layout(); ax.figure.savefig(out / "fraud_by_type.png", dpi=150); plt.close(ax.figure)
    fig, ax = plt.subplots(figsize=(9,5))
    for label, group in df.groupby("isFraud"):
        values = group.amount.clip(lower=1)
        ax.hist(values, bins=60, density=True, histtype="step", linewidth=1.6,
                log=True, label="Fraud" if label else "Legitimate")
    ax.set_xscale("log"); ax.set_title("Transaction amount distribution (log scale)")
    ax.set_xlabel("Amount"); ax.set_ylabel("Density (log scale)"); ax.legend()
    fig.tight_layout(); fig.savefig(out / "amount_distribution.png", dpi=150); plt.close(fig)
    dominant = max(summary["fraud_by_type"], key=summary["fraud_by_type"].get) if fraud.shape[0] else "none"
    (out / "analysis_interpretation.md").write_text(
        "# PaySim data interpretation\n\n"
        f"- The loaded file contains {len(df):,} transactions, of which {len(fraud):,} ({df.isFraud.mean():.3%}) carry the synthetic fraud label.\n"
        f"- The largest labeled fraud count is in `{dominant}` ({summary['fraud_by_type'].get(dominant, 0):,} rows).\n"
        f"- Transaction volume is highest for `{df.type.value_counts().idxmax()}` ({int(df.type.value_counts().max()):,} rows).\n"
        f"- Labeled-fraud amounts have median {fraud.amount.median():,.2f}; legitimate amounts have median {legit.amount.median():,.2f}.\n"
        "- Amount distributions are highly skewed; the chart uses logarithmic axes for readability.\n"
        "\nThese are descriptive results on synthetic PaySim data and do not validate real banking performance.\n",
        encoding="utf-8")
    return summary
