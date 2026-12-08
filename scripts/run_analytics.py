import argparse
import pandas as pd
from src.config import DATA_PATH, REPORTS, rooted
from src.analytics import analyze

if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("--data",default=str(DATA_PATH)); a=p.parse_args()
    print(analyze(pd.read_parquet(rooted(__import__('pathlib').Path(a.data))),rooted(REPORTS)))
