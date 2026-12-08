"""Execute the 11 numbered project notebooks in repository order."""
import argparse
from pathlib import Path
import sys

from ipykernel.kernelspec import install as install_kernel
from jupyter_client.kernelspec import KernelSpecManager, NoSuchKernel
import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
KERNEL_NAME = "finguard-runner"
NOTEBOOKS = [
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
]
SUPPLEMENTARY_NOTEBOOKS = [
    "10_powerbi_exports.ipynb",
    "11_saved_model_prediction.ipynb",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-supplementary",
        action="store_true",
        help="Also execute the two optional export and saved-model prediction notebooks",
    )
    parser.add_argument(
        "--from-notebook",
        choices=NOTEBOOKS + SUPPLEMENTARY_NOTEBOOKS,
        help="Resume at this notebook filename",
    )
    args = parser.parse_args()
    selected_notebooks = NOTEBOOKS + (SUPPLEMENTARY_NOTEBOOKS if args.include_supplementary else [])
    if args.from_notebook and args.from_notebook not in selected_notebooks:
        parser.error("--from-notebook points to a supplementary notebook; pass --include-supplementary")
    start = selected_notebooks.index(args.from_notebook) if args.from_notebook else 0
    try:
        kernel = KernelSpecManager().get_kernel_spec(KERNEL_NAME)
    except NoSuchKernel:
        kernel = None
    if kernel is None or Path(kernel.argv[0]).resolve() != Path(sys.executable).resolve():
        install_kernel(
            user=False,
            kernel_name=KERNEL_NAME,
            display_name="FinGuard (current environment)",
            prefix=sys.prefix,
        )
    for filename in selected_notebooks[start:]:
        path = ROOT / "notebooks" / filename
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        client = NotebookClient(
            notebook,
            timeout=3600,
            kernel_name=KERNEL_NAME,
            resources={"metadata": {"path": str(ROOT)}},
            allow_errors=False,
        )
        client.execute()
        nbformat.write(notebook, path)
        print(f"EXECUTED {filename}", flush=True)


if __name__ == "__main__":
    main()
