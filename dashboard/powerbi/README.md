# FinGuard Power BI report

The Power BI project is maintained as an editable PBIP report in this folder. The report has four pages: **Executive Overview**, **Transaction Analytics**, **Fraud Intelligence** and **Model Performance**. `FinGuard_final.pbix` is the Desktop-generated PBIX snapshot. The PBIP semantic model and report definitions are the source-controlled source of truth.

The report imports five aggregate CSV exports. It does not import row-level transaction detail. Full-dataset totals come from the complete-data Python outputs; the risk summary is a later-period holdout result and is not a live alert feed.

## Configure the data-folder parameter

All five CSV queries use one semantic-model parameter, `FinGuardProjectFolder`. The default value in the TMDL model is the generic placeholder `C:\FINGUARD_PROJECT_ROOT`, not a machine-specific path.

On a local checkout:

1. Open `dashboard/powerbi/FinGuard.pbip` in Power BI Desktop.
2. Select **Home → Transform data**.
3. In Power Query Editor select **Home → Manage Parameters → Edit Parameters**.
4. Set `FinGuardProjectFolder` to the local FinGuard repository root, for example `C:\path\to\Finguard` (do not add the `dashboard\powerbi\exports` suffix).
5. Select **OK**, then **Close & Apply**.
6. Select **Refresh** and confirm all five aggregate queries load without errors.

Each query resolves its CSV under:

```text
<FinGuardProjectFolder>\dashboard\powerbi\exports\<file-name>.csv
```

The five M partitions concatenate the configured folder with their relative paths. Do not replace the parameter with a user-specific path in an individual table definition. The local parameter value is a setting for the current checkout; when sharing the PBIP, use the generic default and these setup instructions.

## CSV inputs

| Relative path | Semantic-model table | Columns and types |
|---|---|---|
| `dashboard/powerbi/exports/transactions_by_type.csv` | `transactions_by_type` | `type` text; `transactions` whole number; `value` decimal number; `frauds` whole number; `fraud_rate` decimal number |
| `dashboard/powerbi/exports/transactions_by_step.csv` | `transactions_by_step` | `step`, `transactions`, `frauds` whole numbers; `value` decimal number |
| `dashboard/powerbi/exports/fraud_by_type.csv` | `fraud_by_type` | `type` text; `fraudulent_transactions` whole number; `fraud_rate` decimal number |
| `dashboard/powerbi/exports/risk_summary_by_step_type.csv` | `risk_summary_by_step_type` | `step`, `transaction_count`, `high_risk_count`, `fraud_count`, `true_positive`, `false_positive` whole numbers; `type` text; `threshold` decimal number |
| `dashboard/powerbi/exports/model_performance.csv` | `model_performance` | `model`, `selection_basis` text; `train_rows`, `available_train_rows`, `validation_rows`, `test_rows`, `tn`, `fp`, `fn`, `tp` whole numbers; all score/rate/threshold columns decimal numbers |

The current model has seven tables: the five CSV-backed tables, a calculated `TransactionType` dimension and a measure-host table named `Table`. The optional 6,362,620-row Parquet detail dataset is not part of this report.

## Relationships

These are the relationships in `FinGuard.SemanticModel/definition/relationships.tmdl`. They are active, single-direction relationships:

| One side | Many side | Cardinality | Filter direction |
|---|---|---|---|
| `TransactionType[type]` | `transactions_by_type[type]` | 1:* | `TransactionType` → `transactions_by_type` |
| `TransactionType[type]` | `fraud_by_type[type]` | 1:* | `TransactionType` → `fraud_by_type` |
| `TransactionType[type]` | `risk_summary_by_step_type[type]` | 1:* | `TransactionType` → `risk_summary_by_step_type` |
| `transactions_by_step[step]` | `risk_summary_by_step_type[step]` | 1:* | `transactions_by_step` → `risk_summary_by_step_type` |

`model_performance` and the measure-host `Table` are disconnected. Do not create fact-to-fact relationships or use summary-table totals as if they were row-level transaction measures.

## Explicit DAX measures in the saved model

The semantic model currently contains **3 explicit DAX measures**. The earlier handoff included additional proposed formulas; they are not saved measures in this aggregate-only model.

```DAX
Fraud Rate =
DIVIDE(
    SUM(transactions_by_type[frauds]),
    SUM(transactions_by_type[transactions])
)

RF holdout high risk (filtered) =
SUM('risk_summary_by_step_type'[high_risk_count])

Legitimate Transactions =
SUM(transactions_by_type[transactions])
    - SUM(transactions_by_type[frauds])
```

Other KPI cards and model-comparison values use imported CSV columns and visual aggregations. The holdout high-risk measure is scoped to `risk_summary_by_step_type`; keep it labeled as a **Random Forest holdout** result, never a live alert count or full-dataset prediction count.

## Verified data and model metrics

The aggregate exports reconcile to **6,362,620** total transactions and **8,213** fraud labels (about **0.1291%**) for the complete PaySim dataset. The holdout risk export contains **1,293,523** transactions and **4,258** fraud labels. At the Random Forest's validation-selected threshold of about **0.50**, the holdout predicts **4,244** transactions as high risk: TP=4,243, FP=1.

Selection metrics are computed on validation data. Precision/recall/F1, ROC-AUC/PR-AUC and confusion counts below are from the untouched later-period holdout.

| Model | Validation PR-AUC | Selected threshold | Holdout precision | Holdout recall | Holdout F1 | Holdout ROC-AUC | Holdout PR-AUC | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 1.000000 | 0.50 | 0.999764 | 0.996477 | 0.998118 | 1.000000 | 0.999986 | 1,289,264 / 1 / 15 / 4,243 |
| XGBoost | 0.999462 | 0.95 | 0.998823 | 0.996712 | 0.997767 | 0.999998 | 0.999522 | 1,289,260 / 5 / 14 / 4,244 |
| Decision Tree | 0.994690 | 0.95 | 0.998827 | 0.999765 | 0.999296 | 0.999881 | 0.998593 | 1,289,260 / 5 / 1 / 4,257 |
| Logistic Regression | 0.104900 | 0.95 | 0.654934 | 0.266557 | 0.378902 | 0.968909 | 0.367442 | 1,288,667 / 598 / 3,123 / 1,135 |

These unusually strong tree-model scores reflect PaySim's synthetic fraud-generation rules. They are not real-world banking validation.

## Four report pages

### 1. Executive Overview

- Full-dataset transaction, value, fraud-label and fraud-rate KPIs.
- Holdout high-risk KPI clearly labeled with the threshold and holdout scope.
- Transaction-volume/value trends by step and summary by type.
- Full-range step and transaction-type slicers.

### 2. Transaction Analytics

- Transaction volume and value by transaction type.
- Transaction count/value over simulated step.
- Full-range step and type slicers.
- All values are aggregate exports, not row-level transaction detail.

### 3. Fraud Intelligence

- Fraud labels and rate by transaction type.
- Fraud labels over step and risk-summary breakdowns.
- Historical synthetic fraud labels are presented as retrospective investigation data.
- Full-range slicers are cleared by default.

### 4. Model Performance

- Side-by-side Logistic Regression, Decision Tree, Random Forest and XGBoost results.
- Validation PR-AUC and validation-selected threshold are shown separately from holdout metrics.
- Holdout precision, recall, F1, ROC-AUC, PR-AUC, false-positive/false-negative rates and confusion counts.
- Page note identifies synthetic PaySim evaluation and the later-period holdout scope.

## Screenshots

All four PBIP pages were visually checked in Power BI Desktop after refreshing the five CSV queries. No screenshot image files have been captured into `docs/screenshots/` yet. Add screenshots there only after capturing the actual report pages; do not treat this guide as evidence that image files exist.

## Data and licensing note

The CSV exports are aggregate results from the synthetic PaySim dataset. The full raw CSV and processed Parquet are not distributed. Consult the [Kaggle PaySim source](https://www.kaggle.com/datasets/ealaxi/paysim1) for current access and license terms, and confirm attribution/share-alike obligations before redistribution of data or derivative artifacts.

The root [MIT License](../../LICENSE) covers original FinGuard code and report definitions only. It does not license PaySim, the aggregate CSV exports, the final PBIX, third-party Power BI resources, or package dependencies. The five CSV exports and `FinGuard_final.pbix` are ignored by Git pending confirmation of redistribution terms. After the local dataset, analytics summaries, trained model and model metadata are available, regenerate the local exports from the repository root with `python -m scripts.export_powerbi`, then set `FinGuardProjectFolder` and refresh the PBIP in Power BI Desktop.
