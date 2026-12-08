import argparse
import json
from src.config import DATA_PATH, rooted
from src.database import load_parquet_to_postgres

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description="Bulk load processed Parquet into local PostgreSQL")
    parser.add_argument("--data", default=str(DATA_PATH))
    parser.add_argument("--chunksize", type=int, default=50000)
    args=parser.parse_args()
    result = load_parquet_to_postgres(rooted(__import__('pathlib').Path(args.data)), args.chunksize)
    print(json.dumps({**result, "indexes_created": True}, indent=2))
