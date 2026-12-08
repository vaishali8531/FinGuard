# Notebook guide

The repository contains 13 notebooks. The established `python -m scripts.run_notebooks` runner intentionally executes the **11 core workflows** in the order below. It validates notebooks and uses the shared `src/` modules rather than duplicating their implementations.

## Core notebooks

| Order | Notebook | Purpose |
|---:|---|---|
| 1 | `01_data_understanding.ipynb` | Dataset schema and initial checks |
| 2 | `02_data_cleaning.ipynb` | Calls the reusable ingestion and data-quality workflow |
| 3 | `03_exploratory_data_analysis.ipynb` | Complete-data EDA summaries |
| 4 | `04_statistical_analysis.ipynb` | Statistical comparisons from shared analytics code |
| 5 | `05_sql_analysis.ipynb` | Runs the reusable SQL validation workflow against the configured PostgreSQL database; requires a local database login and imported transaction table |
| 6 | `06_feature_engineering.ipynb` | Decision-time and retrospective feature boundaries |
| 7 | `07_baseline_models.ipynb` | Baseline supervised classifiers |
| 8 | `08_advanced_models.ipynb` | Random Forest and XGBoost workflows |
| 9 | `09_anomaly_detection.ipynb` | Sampled Isolation Forest workflow |
| 10 | `10_model_evaluation.ipynb` | Saved-model validation/holdout metrics and plots |
| 11 | `11_model_explainability.ipynb` | SHAP global explanation |

## Supplementary notebooks

These two notebooks are deliberately not in the default runner because they export Power BI assets or score an already-trained model rather than adding another core analytical stage:

- `10_powerbi_exports.ipynb` — refreshes the five aggregate Power BI CSV exports using the reusable export script.
- `11_saved_model_prediction.ipynb` — loads a saved model and demonstrates prediction on supplied input rows.

The supplementary filenames share numeric prefixes with core notebooks. They are kept as-is to preserve saved work; the runner defaults to its 11-file core list. To execute the two supplementary notebooks separately after the core run, use:

```powershell
python -m scripts.run_notebooks --include-supplementary --from-notebook 10_powerbi_exports.ipynb
```

The export notebook calls the shared Power BI export script; the prediction notebook loads the existing saved model rather than training another model.

## Reproducibility notes

Run the core set from the project root with:

```powershell
python -m scripts.run_notebooks
```

The runner requires the pinned dependencies and creates or reuses a dedicated `finguard-runner` Jupyter kernel for the current environment. Notebook 05 requires a working PostgreSQL login and the complete transaction import. Model notebooks can be resource-intensive. The project metrics are recorded in `reports/validated_run/model_comparison.csv`; they describe the current synthetic PaySim split and sample, not general banking performance.
