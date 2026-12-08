"""Create and inspect the FinGuard PostgreSQL schema without loading data."""
import json

from src.database import initialize_schema


if __name__ == "__main__":
    print(json.dumps(initialize_schema(), indent=2))
