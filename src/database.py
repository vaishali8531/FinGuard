"""PostgreSQL connection, reachability check and bulk loading from Parquet."""
import io
import math
import os
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Database utilities are also invoked directly by scripts. Load the project
# environment here so those entry points consistently read the root .env file.
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

def engine_from_env():
    url = os.getenv("DATABASE_URL")
    if url:
        return create_engine(url, pool_pre_ping=True)
    user = os.getenv("PGUSER")
    password = os.getenv("PGPASSWORD")
    if not user:
        raise ValueError("Set PGUSER and (if required by PostgreSQL) PGPASSWORD in .env or the process environment.")
    url = URL.create("postgresql+psycopg2", username=user, password=password or "",
        host=os.getenv("PGHOST", "localhost"), port=int(os.getenv("PGPORT", "5432")),
        database=os.getenv("PGDATABASE", "finguard"))
    return create_engine(url, pool_pre_ping=True)

def check_connection():
    """Raise the driver's connection error or return server/database identity."""
    engine = engine_from_env()
    with engine.connect() as conn:
        row = conn.execute(text("SELECT current_database(), current_user, version()")).one()
    return {"database": row[0], "user": row[1], "server_version": row[2]}

def _prepare_schema(engine):
    schema = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"
    # The schema file contains simple DDL statements; execute separately for psycopg compatibility.
    statements = [part.strip() for part in schema.read_text(encoding="utf-8").split(";") if part.strip()]
    with engine.begin() as conn:
        for statement in statements:
            if not statement.startswith("--"):
                conn.execute(text(statement))

def initialize_schema():
    """Create the transaction table and indexes, then return its observed structure."""
    engine = engine_from_env()
    _prepare_schema(engine)
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = current_schema() AND table_name = 'transactions'
            ORDER BY ordinal_position
        """)).all()
        count = conn.execute(text("SELECT COUNT(*) FROM transactions")).scalar_one()
    return {"table": "transactions", "columns": [dict(row._mapping) for row in rows], "rows_before_load": int(count)}

def _copy_frame(connection, frame):
    columns = ["step", "type", "amount", "nameOrig", "oldbalanceOrg", "newbalanceOrig",
               "nameDest", "oldbalanceDest", "newbalanceDest", "isFraud", "isFlaggedFraud"]
    buf = io.StringIO()
    frame[columns].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    cursor = connection.cursor()
    cursor.copy_expert(f"COPY transactions ({','.join(columns)}) FROM STDIN WITH (FORMAT CSV, NULL '\\N')", buf)
    cursor.close()

def load_to_postgres(df: pd.DataFrame, chunksize=50_000):
    engine = engine_from_env()
    _prepare_schema(engine)
    raw = engine.raw_connection()
    try:
        for start in range(0, len(df), chunksize):
            _copy_frame(raw, df.iloc[start:start + chunksize])
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()
    with engine.begin() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_transactions_step ON transactions(step)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_transactions_fraud_type ON transactions(isFraud, type)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_transactions_origin ON transactions(nameOrig)"))

def load_parquet_to_postgres(path: str | Path, chunksize=50_000):
    """Bulk COPY a Parquet dataset in record batches without loading it all into memory."""
    engine = engine_from_env()
    _prepare_schema(engine)
    with engine.connect() as conn:
        existing_rows = conn.execute(text("SELECT COUNT(*) FROM transactions")).scalar_one()
    if existing_rows:
        raise RuntimeError(
            f"transactions already contains {existing_rows:,} rows; refusing to append a duplicate dataset. "
            "Use an empty table or prepare an explicitly approved replacement first."
        )
    raw = engine.raw_connection()
    parquet = pq.ParquetFile(path)
    expected_rows = parquet.metadata.num_rows
    expected_fraud = 0
    expected_amount = 0.0
    try:
        for batch in parquet.iter_batches(batch_size=chunksize):
            frame = batch.to_pandas()
            expected_fraud += int(frame["isFraud"].sum())
            expected_amount += float(frame["amount"].sum())
            _copy_frame(raw, frame)
        cursor = raw.cursor()
        cursor.execute("SELECT COUNT(*), COALESCE(SUM(isFraud),0), COALESCE(SUM(amount),0) FROM transactions")
        actual_rows, actual_fraud, actual_amount = cursor.fetchone()
        cursor.close()
        if actual_rows != expected_rows or actual_fraud != expected_fraud or not math.isclose(
            float(actual_amount), expected_amount, rel_tol=1e-10, abs_tol=0.01
        ):
            raise RuntimeError(
                "PostgreSQL integrity check failed before commit: "
                f"expected rows/fraud/value={expected_rows}/{expected_fraud}/{expected_amount:.2f}, "
                f"received={actual_rows}/{actual_fraud}/{float(actual_amount):.2f}"
            )
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()
    with engine.begin() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_transactions_step ON transactions(step)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_transactions_fraud_type ON transactions(isFraud, type)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_transactions_origin ON transactions(nameOrig)"))
    return {"rows": int(actual_rows), "fraud_count": int(actual_fraud), "transaction_value": float(actual_amount)}
