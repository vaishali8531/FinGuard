# FinGuard

FinGuard is a reproducible financial transaction analytics and fraud-classification demonstration built with the **synthetic PaySim mobile-money dataset**. It is an educational analytics project, not a real-bank validation or production fraud system.

## Project overview

The project processes PaySim transactions, produces descriptive and SQL analytics, compares supervised classifiers using a chronological split, evaluates a sampled Isolation Forest workflow, explains a saved Random Forest with SHAP, and presents results through Streamlit and a four-page Power BI report.

### Verified data and evaluation snapshot

- Full dataset: **6,362,620** transactions and **8,213** fraud labels (**0.1291%**).
- PostgreSQL 18.7 local database: the `transactions` table contains **6,362,620** rows and **8,213** positive labels. The analytics checks compare source counts, fraud labels, total value and transaction-type aggregates.
- Chronological split: 4,042,474 rows in the fit pool, 1,026,623 validation rows and 1,293,523 later-period holdout rows. Each classifier was fit on a stratified 100,000-row sample of the fit pool.
- Thresholds and model selection use validation data. The holdout was not used to choose the model or operating threshold.
- PaySim is synthetic. Its simulator-specific fraud rules make this dataset unusually separable; these results are not evidence of real-world banking performance.

| Model | Validation PR-AUC | Validation threshold | Holdout precision | Holdout recall | Holdout F1 | Holdout ROC-AUC | Holdout PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 1.000000 | 0.50 | 0.999764 | 0.996477 | 0.998118 | 1.000000 | 0.999986 |
| XGBoost | 0.999462 | 0.95 | 0.998823 | 0.996712 | 0.997767 | 0.999998 | 0.999522 |
| Decision Tree | 0.994690 | 0.95 | 0.998827 | 0.999765 | 0.999296 | 0.999881 | 0.998593 |
| Logistic Regression | 0.104900 | 0.95 | 0.654934 | 0.266557 | 0.378902 | 0.968909 | 0.367442 |

The Random Forest operating threshold is selected on validation data. On the holdout it predicts 4,244 transactions as high risk (4,243 true positives and 1 false positive). This is a historical holdout result, not a live alert count.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the data flow and decision-time/retrospective feature boundary.

```mermaid
flowchart LR
    A[PaySim CSV<br/>downloaded locally] --> B[Chunked validation and cleaning]
    B --> C[Processed Parquet]
    C --> D[Analytics and statistical summaries]
    C --> E[PostgreSQL transactions table]
    E --> F[45 read-only SQL analytics]
    C --> G[Decision-time feature builder]
    G --> H[Chronological fit / validation / holdout]
    H --> I[Four classifiers and holdout evaluation]
    I --> J[Streamlit risk and explanation app]
    I --> K[SHAP global explanation]
    D --> L[Power BI aggregate CSV exports]
    I --> L
    L --> M[Four-page Power BI dashboard]
    C --> N[Separate retrospective balance audit]
```

Decision-time features exclude post-event balances, `isFlaggedFraud`, account identifiers and target labels. Retrospective balance checks are kept separate from model inputs.

## Main components

- **Data processing and EDA:** chunked CSV validation, Parquet output, data-quality checks, transaction-type/time summaries, amount analysis and statistical comparisons.
- **PostgreSQL and SQL:** a transaction fact table, bulk `COPY` loading and 45 read-only analytics queries.
- **Machine learning:** Logistic Regression, Decision Tree, Random Forest and XGBoost pipelines; chronological validation/holdout evaluation; validation-selected thresholds.
- **Anomaly detection:** Isolation Forest fit on 160,000 rows and audited on a separate 40,000-row sample. The observed audit precision was 0.54%, recall 31.25% and F1 0.0106. An anomaly is not a confirmed fraud.
- **Explainability:** a capped-sample global SHAP summary for the saved Random Forest. The leading features are simulator-derived balance and amount features; importance is not causality.
- **Streamlit:** interactive overview, transaction/fraud analytics, model results, decision-time risk scoring and explanations.
- **Power BI:** editable PBIP source at [`dashboard/powerbi/FinGuard.pbip`](dashboard/powerbi/FinGuard.pbip), a four-page report, five aggregate CSV exports and a local final PBIX snapshot. The semantic model has **3 explicit DAX measures**; other visuals use imported columns and visual aggregations. The handoff guide distinguishes current model content from optional formula examples.

## Dashboard screenshots

Power BI Desktop refreshed the five CSV queries and all four report pages were visually checked on this machine. Screenshot files have **not** been captured into the repository yet, so no image links are shown. After capturing real screenshots, place them in [`docs/screenshots/`](docs/screenshots/) and update the table there. The Streamlit screenshot is optional and is not currently included.

## Dataset source and licensing

The dataset is **not included** in this repository. Download the PaySim distribution from the [Kaggle dataset page](https://www.kaggle.com/datasets/ealaxi/paysim1), place `PS_20174392719_1491204439457_log.csv` in `data/raw/`, and review the source page's current access and license terms before use. The [original PaySim simulator repository](https://github.com/EdgarLopezPhD/PaySim) provides the project citation.

The full dataset and processed Parquet are excluded from Git. FinGuard does not redistribute PaySim rows. Confirm the applicable dataset terms, attribution and any share-alike obligations before publishing derivative data or artifacts. The root [MIT License](LICENSE) covers only original FinGuard-authored code. It does not cover PaySim, derived data or results, third-party assets, or dependencies; those remain under their separate terms. The Power BI CSV exports and final PBIX are locally ignored until redistribution terms for those PaySim-derived artifacts are confirmed.

See [`data/README.md`](data/README.md) for local placement and verification details.

## Installation

The pinned dependency set requires Python 3.11 or newer (the pinned scikit-learn and SciPy versions set that minimum); it was checked in the local Python 3.13.7 environment. From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `PAYSIM_INPUT`, `FINGUARD_DATA`, `FINGUARD_MODEL` and `RANDOM_STATE` in `.env` only when the defaults do not fit your local layout. For PostgreSQL, set `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` and `PGPASSWORD` in the ignored local `.env` file. Never commit `.env`; `.env.example` contains blank credential fields. A `DATABASE_URL` can be supplied through the process environment instead.

## Run the pipeline

After placing the CSV under `data/raw/` and configuring PostgreSQL credentials if database steps are needed:

```powershell
python -m scripts.ingest
python -m scripts.run_analytics
python -m scripts.initialize_database
python -m scripts.load_database
python -m scripts.validate_sql
python -m scripts.train
python -m scripts.evaluate_saved
python -m scripts.run_anomaly
python -m scripts.explain
python -m scripts.run_notebooks
python -m streamlit run dashboard/streamlit/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501
```

`scripts.run_notebooks` executes the **11 core notebooks** in order. Two supplementary notebooks are documented in [`notebooks/README.md`](notebooks/README.md); they are not part of the default pipeline.

To refresh the five Power BI aggregate tables, open the PBIP in Power BI Desktop and set the required `FinGuardProjectFolder` parameter to the local repository root once. Then refresh the model. See [`dashboard/powerbi/README.md`](dashboard/powerbi/README.md) for the exact steps and data model.

## Tests and reproducibility

Run the automated tests with:

```powershell
python -m pytest -q
```

The tests use small fixtures and do not establish real-world performance. The notebook runner, dependency check, database integration checks and Power BI refresh are reported in [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md).

## Limitations and future work

- PaySim is synthetic and has simulator-specific fraud-generation shortcuts; no real bank or live production performance is claimed.
- Supervised models use a 100,000-row training sample from a larger fit period.
- The operating threshold optimizes validation F1; it is not calibrated to operational fraud costs.
- Isolation Forest results are sample-based and anomalies are not fraud labels.
- Account-history features are omitted until a causal, point-in-time design can be validated.
- The report uses aggregate exports and a holdout-only risk summary; it is not a live monitoring feed.

Future work includes validation on independently sourced real-world data, cost-sensitive threshold selection, point-in-time account history, drift and fairness monitoring, and deployment controls appropriate for a regulated environment.
