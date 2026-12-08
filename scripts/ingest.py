import argparse, json, logging
from src.config import RAW_PATH, REPORTS, DATA_PATH, rooted
from src.data.ingestion import process_to_parquet

def main():
    p=argparse.ArgumentParser(description="Validate PaySim CSV and write Parquet")
    p.add_argument("--input",default=str(RAW_PATH)); p.add_argument("--output",default=str(DATA_PATH)); p.add_argument("--chunksize",type=int,default=500000)
    a=p.parse_args(); logging.basicConfig(level=logging.INFO)
    report=process_to_parquet(rooted(__import__('pathlib').Path(a.input)),rooted(__import__('pathlib').Path(a.output)),rooted(REPORTS)/"data_quality.json",a.chunksize)
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
