# FinGuard architecture and data boundaries

FinGuard has two distinct data paths: an online-style decision-time scoring path and a retrospective forensic analysis path. The current dataset is synthetic PaySim; the architecture demonstrates analytical separation and does not represent a production bank system.

```mermaid
flowchart TB
    A[PaySim CSV<br/>download locally] --> B[Chunked validation and cleaning]
    B --> C[Parquet dataset<br/>6,362,620 rows]
    C --> D[EDA and statistical analysis]
    C --> E[PostgreSQL transactions fact]
    E --> F[45 read-only SQL analyses]
    C --> G[Decision-time feature builder]
    G --> H[Chronological fit / validation / holdout split]
    H --> I[Four supervised model pipelines]
    I --> J[Holdout evaluation and threshold reports]
    J --> K[Streamlit risk scoring and model views]
    J --> L[Power BI aggregate exports]
    J --> M[Global SHAP summary]
    L --> N[Four-page Power BI report]
    C --> O[Retrospective balance audit]
    O -. excluded from model inputs .-> G
```

## Data flow

1. `scripts.ingest` validates the PaySim schema in chunks, converts the source types and writes `data/processed/transactions.parquet` plus a quality report. The raw source and processed Parquet are local, ignored files.
2. `scripts.run_analytics` creates transaction, fraud, time and amount summaries from the complete Parquet dataset.
3. `scripts.load_database` imports the processed rows into PostgreSQL with `COPY`. The `transactions` table is checked against source row count, fraud labels, total transaction value and transaction-type aggregates.
4. `scripts.validate_sql` executes the analysis statements in a read-only transaction. It also compares independent database totals to the Python analytics summaries.
5. `src/features/engineering.py` constructs decision-time predictors and separates retrospective diagnostics. Model splitting is chronological: fit period, later validation period, then untouched holdout.
6. Four supervised pipelines train from a 100,000-row stratified sample of the fit pool. Model choice and operating threshold selection use validation data. Holdout metrics are computed after selection.
7. Evaluation outputs feed Streamlit, SHAP and the aggregate Power BI exports. The Power BI model imports five summarized CSV tables rather than the 6.36-million-row detail dataset.

## Decision-time boundary

The fraud classifier does not use `newbalanceOrig`, `newbalanceDest`, `isFlaggedFraud`, account identifiers or target labels as decision-time predictors. Current balance and transaction fields are available before a transaction is accepted; post-event balance fields are reserved for the separate retrospective audit. Future account activity is not incorporated.

Isolation Forest is a separate unsupervised workflow. Its anomaly flag is not a confirmed fraud label. SHAP describes the fitted model's behavior on a capped sample and does not establish causation.

## Verification snapshot

- Full PaySim data: 6,362,620 rows and 8,213 fraud labels.
- PostgreSQL 18.7 table: 6,362,620 rows and 8,213 fraud labels; aggregate checks are documented in `docs/PROJECT_STATUS.md`.
- Temporal split: 4,042,474 fit-pool rows, 1,026,623 validation rows and 1,293,523 holdout rows. Fit sample per classifier: 100,000.
- The Random Forest holdout PR-AUC is 0.999986 at the threshold selected on validation (about 0.50). These values are synthetic PaySim results.
- Power BI Desktop refreshed all five CSV-backed PBIP queries from the local project folder and rendered all four pages. The saved `FinGuardProjectFolder` parameter has been restored to the generic `C:\FINGUARD_PROJECT_ROOT` placeholder; users configure their own checkout root before refresh. The final PBIX reference was not overwritten.
- Power BI aggregate CSVs reconcile to 6,362,620 full-dataset transactions, 8,213 fraud labels and 4,244 Random Forest holdout high-risk predictions (4,243 true positives and 1 false positive).
- The repository contains 11 core notebooks in the established runner and two supplementary notebooks for Power BI exports and saved-model prediction. Screenshot image files have not yet been captured into `docs/screenshots/`.

## Limitations and future work

- PaySim is generated data. Its strong simulator-specific patterns limit transfer to real banking transactions.
- A 100,000-row fit sample is used rather than the full fit pool.
- The threshold maximizes validation F1 rather than an operational loss function.
- Account-history velocity features are excluded until they can be engineered with strict point-in-time windows and temporal boundary tests.
- The dashboard uses aggregate data and a historical holdout risk summary; it is not a real-time alerting system.

Future work should evaluate on independent datasets, tune thresholds with explicit fraud-review costs, test point-in-time behavioral features, and define drift, fairness, access-control and monitoring requirements before any operational deployment.
