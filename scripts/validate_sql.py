"""Execute all read-only analysis SQL files against the configured PostgreSQL database."""
import json
import math
import time
from pathlib import Path

import pandas as pd
import sqlparse
from sqlalchemy import text

from src.database import engine_from_env
from src.config import REPORTS, rooted


def validate_queries():
    engine = engine_from_env()
    sql_dir = Path(__file__).resolve().parents[1] / "sql"
    outcomes = []
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text("SET TRANSACTION READ ONLY"))
            for path in sorted(sql_dir.glob("*.sql")):
                if path.name == "schema.sql":
                    continue
                if path.name == "customer_analysis.sql":
                    # These full-history account groupings are high-cardinality.
                    # Use a transaction-local memory budget and sequential scans
                    # so PostgreSQL avoids repeatedly fetching heap pages through
                    # account indexes. The read-only transaction ends with a rollback.
                    connection.execute(text("SET LOCAL work_mem = '256MB'"))
                    connection.execute(text("SET LOCAL enable_indexscan = off"))
                statements = [s.strip() for s in sqlparse.split(path.read_text(encoding="utf-8")) if s.strip()]
                for index, statement in enumerate(statements, start=1):
                    started = time.perf_counter()
                    result = connection.execute(text(statement))
                    sample = result.fetchmany(3)
                    outcomes.append({
                        "file": path.name,
                        "query": index,
                        "status": "passed",
                        "columns": len(result.keys()),
                        "sample_rows": len(sample),
                        "seconds": round(time.perf_counter() - started, 3),
                    })
            transaction.rollback()
        except Exception:
            transaction.rollback()
            raise
    return outcomes


def verify_aggregates():
    """Compare independent PostgreSQL totals with the source analytics summary."""
    expected = json.loads(rooted(REPORTS / "analytics_summary.json").read_text(encoding="utf-8"))
    expected_types = pd.read_csv(rooted(REPORTS / "type_summary.csv")).set_index("type")
    engine = engine_from_env()
    with engine.connect() as connection:
        rows, fraud, value = connection.execute(text(
            "SELECT COUNT(*), COALESCE(SUM(isFraud),0), COALESCE(SUM(amount),0) FROM transactions"
        )).one()
        type_rows = connection.execute(text(
            "SELECT type, COUNT(*), SUM(isFraud) FROM transactions GROUP BY type ORDER BY type"
        )).all()
    type_results = {kind: {"transactions": int(count), "frauds": int(frauds)}
                    for kind, count, frauds in type_rows}
    type_match = all(
        kind in type_results
        and type_results[kind]["transactions"] == int(expected_types.loc[kind, "transactions"])
        and type_results[kind]["frauds"] == int(expected_types.loc[kind, "frauds"])
        for kind in expected_types.index
    ) and len(type_results) == len(expected_types)
    checks = {
        "rows_match": int(rows) == int(expected["rows"]),
        "fraud_count_match": int(fraud) == int(expected["fraud_count"]),
        "transaction_value_match": math.isclose(float(value), float(expected["transaction_value"]),
                                                 rel_tol=1e-10, abs_tol=0.01),
        "type_aggregates_match": type_match,
    }
    return {"checks": checks, "passed": all(checks.values()),
            "database": {"rows": int(rows), "fraud_count": int(fraud), "transaction_value": float(value)},
            "fraud_by_type": type_results}


if __name__ == "__main__":
    results = validate_queries()
    aggregates = verify_aggregates()
    failures = [row for row in results if row["status"] != "passed"]
    summary = {
        "queries_total": len(results),
        "queries_passed": len(results) - len(failures),
        "queries_failed": failures,
        "max_query_seconds": max((row["seconds"] for row in results), default=0),
        "aggregate_verification": aggregates,
    }
    print(json.dumps(summary, indent=2))
    if failures or not aggregates["passed"]:
        raise SystemExit("SQL execution or aggregate verification failed")
