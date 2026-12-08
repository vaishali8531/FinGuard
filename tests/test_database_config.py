from src.database import engine_from_env

def test_postgres_url_uses_environment(monkeypatch):
    monkeypatch.delenv("DATABASE_URL",raising=False)
    monkeypatch.setenv("PGHOST","127.0.0.1")
    monkeypatch.setenv("PGPORT","5544")
    monkeypatch.setenv("PGDATABASE","finguard")
    monkeypatch.setenv("PGUSER","test_role")
    monkeypatch.setenv("PGPASSWORD","test-secret-only")
    url=engine_from_env().url
    assert (url.host,url.port,url.database,url.username,url.password)==(
        "127.0.0.1",5544,"finguard","test_role","test-secret-only")
