from pathlib import Path

import sqlparse


ROOT = Path(__file__).resolve().parents[1]


def test_analysis_sql_assets_are_read_only_selects():
    files = [path for path in (ROOT / "sql").glob("*.sql") if path.name != "schema.sql"]
    statements = [
        statement.strip()
        for path in files
        for statement in sqlparse.split(path.read_text(encoding="utf-8"))
        if statement.strip()
    ]
    assert len(statements) == 45
    assert all(sqlparse.parse(statement)[0].get_type() == "SELECT" for statement in statements)


def test_schema_contains_expected_idempotent_ddl():
    schema = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    statements = [s.strip() for s in sqlparse.split(schema) if s.strip()]
    assert len(statements) == 6
    assert all(sqlparse.parse(statement)[0].get_type() == "CREATE" for statement in statements)
    assert all("IF NOT EXISTS" in statement.upper() for statement in statements)
