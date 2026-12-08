from pathlib import Path
import ast

import nbformat


ROOT = Path(__file__).resolve().parents[1]


def test_all_project_notebooks_are_valid_nbformat():
    notebooks = sorted((ROOT / "notebooks").glob("*.ipynb"))
    required = {
        "01_data_understanding.ipynb",
        "02_data_cleaning.ipynb",
        "03_exploratory_data_analysis.ipynb",
        "04_statistical_analysis.ipynb",
        "05_sql_analysis.ipynb",
        "06_feature_engineering.ipynb",
        "07_baseline_models.ipynb",
        "08_advanced_models.ipynb",
        "09_anomaly_detection.ipynb",
        "10_model_evaluation.ipynb",
        "11_model_explainability.ipynb",
    }
    assert required.issubset({path.name for path in notebooks})
    for path in notebooks:
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        for cell in notebook.cells:
            if cell.cell_type == "code":
                ast.parse(cell.source, filename=str(path))
