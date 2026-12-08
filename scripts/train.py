import argparse
import pandas as pd
from src.config import DATA_PATH, rooted
from src.models.train import train_models
if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("--data",default=str(DATA_PATH)); a=p.parse_args()
    print(train_models(pd.read_parquet(rooted(__import__('pathlib').Path(a.data))).sort_values("step")))
