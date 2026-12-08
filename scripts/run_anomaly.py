import json, argparse
import pandas as pd
from pathlib import Path
from src.config import DATA_PATH, REPORTS, rooted
from src.models.anomaly import fit_isolation_forest
if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("--data",default=str(DATA_PATH)); a=p.parse_args()
    result,audit=fit_isolation_forest(pd.read_parquet(rooted(Path(a.data))))
    out=rooted(REPORTS); out.mkdir(parents=True,exist_ok=True)
    (out/"anomaly_metrics.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    audit.to_csv(out/"anomaly_audit_sample.csv",index=False)
    print(json.dumps(result,indent=2))
