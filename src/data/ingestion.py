"""Chunked PaySim ingestion with explicit validation and quality reporting."""
import json
import logging
from pathlib import Path
import pandas as pd

LOGGER = logging.getLogger(__name__)
REQUIRED_COLUMNS = ["step", "type", "amount", "nameOrig", "oldbalanceOrg", "newbalanceOrig",
                    "nameDest", "oldbalanceDest", "newbalanceDest", "isFraud", "isFlaggedFraud"]
NUMERIC_COLUMNS = ["step", "amount", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest",
                   "newbalanceDest", "isFraud", "isFlaggedFraud"]

def validate_columns(columns):
    missing = sorted(set(REQUIRED_COLUMNS) - set(columns))
    if missing:
        raise ValueError(f"Input is missing required PaySim columns: {missing}")

def load_csv(path: str | Path, chunksize: int = 500_000) -> tuple[pd.DataFrame, dict]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"PaySim CSV not found at {path}. Download it from Kaggle and place it there.")
    header = pd.read_csv(path, nrows=0)
    validate_columns(header.columns)
    frames, missing, duplicate_count, rows, memory_before = [], {}, 0, 0, 0
    for chunk in pd.read_csv(path, chunksize=chunksize):
        validate_columns(chunk.columns)
        rows += len(chunk)
        memory_before += int(chunk.memory_usage(deep=True).sum())
        for col in NUMERIC_COLUMNS:
            chunk[col] = pd.to_numeric(chunk[col], errors="coerce")
        missing_chunk = chunk.isna().sum()
        for col, count in missing_chunk.items():
            missing[col] = missing.get(col, 0) + int(count)
        duplicate_count += int(chunk.duplicated().sum())
        # Categories avoid storing repeated transaction type strings per row.
        chunk["type"] = chunk["type"].astype("category")
        frames.append(chunk)
    df = pd.concat(frames, ignore_index=True)
    invalid = {
        "negative_amount": int((df.amount < 0).sum()),
        "negative_step": int((df.step < 0).sum()),
        "invalid_fraud_label": int((~df.isFraud.isin([0, 1])).sum()),
        "invalid_flag_label": int((~df.isFlaggedFraud.isin([0, 1])).sum()),
    }
    report = {"source": str(path), "rows": len(df), "columns": len(df.columns),
              "missing_values": missing, "duplicate_rows": duplicate_count, "invalid_values": invalid,
              "memory_bytes_before_optimization": memory_before,
              "memory_bytes_after_optimization": int(df.memory_usage(deep=True).sum()),
              "cleaning_policy": "No rows dropped or outliers removed; issues are reported for review."}
    return df, report

def process_to_parquet(source: str | Path, output: str | Path, report_path: str | Path,
                       chunksize: int = 500_000) -> dict:
    """Stream CSV chunks into Parquet; preserve rows and aggregate quality checks."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    source = Path(source)
    if not source.exists():
        raise FileNotFoundError(f"PaySim CSV not found at {source}. Download it from Kaggle and place it there.")
    validate_columns(pd.read_csv(source, nrows=0).columns)
    output, report_path = Path(output), Path(report_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    totals = {"rows": 0, "missing_values": {}, "duplicate_rows_within_chunk": 0,
              "invalid_values": {"negative_amount": 0, "negative_step": 0,
                  "invalid_fraud_label": 0, "invalid_flag_label": 0},
              "memory_bytes_before_optimization": 0, "memory_bytes_after_optimization": 0}
    writer = None
    for chunk in pd.read_csv(source, chunksize=chunksize):
        validate_columns(chunk.columns)
        for col in NUMERIC_COLUMNS:
            chunk[col] = pd.to_numeric(chunk[col], errors="coerce")
        totals["rows"] += len(chunk)
        totals["memory_bytes_before_optimization"] += int(chunk.memory_usage(deep=True).sum())
        for col, count in chunk.isna().sum().items():
            totals["missing_values"][col] = totals["missing_values"].get(col, 0) + int(count)
        totals["duplicate_rows_within_chunk"] += int(chunk.duplicated().sum())
        checks = {"negative_amount": chunk.amount < 0, "negative_step": chunk.step < 0,
                  "invalid_fraud_label": ~chunk.isFraud.isin([0, 1]),
                  "invalid_flag_label": ~chunk.isFlaggedFraud.isin([0, 1])}
        for name, mask in checks.items():
            totals["invalid_values"][name] += int(mask.sum())
        chunk["type"] = chunk["type"].astype("string")
        table = pa.Table.from_pandas(chunk, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(output, table.schema, compression="snappy")
        writer.write_table(table)
        totals["memory_bytes_after_optimization"] += int(chunk.memory_usage(deep=True).sum())
    if writer is None:
        raise ValueError("CSV contains no transaction rows")
    writer.close()
    report = {"source": str(source), "columns": len(REQUIRED_COLUMNS), **totals,
              "parquet_path": str(output),
              "duplicate_note": "Duplicate count is within each chunk; cross-chunk duplicates are not counted.",
              "cleaning_policy": "No rows dropped or outliers removed; issues are reported for review."}
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    LOGGER.info("Wrote %s rows to %s", totals["rows"], output)
    return report
