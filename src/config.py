from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
RAW_PATH = Path(os.getenv("PAYSIM_INPUT", "data/raw/PS_20174392719_1491204439457_log.csv"))
DATA_PATH = Path(os.getenv("FINGUARD_DATA", "data/processed/transactions.parquet"))
MODEL_PATH = Path(os.getenv("FINGUARD_MODEL", "models/validated_run/final_model.joblib"))
REPORTS = Path("reports/outputs")
RANDOM_STATE = int(os.getenv("RANDOM_STATE", "42"))

def rooted(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path
