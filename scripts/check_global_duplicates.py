"""Count exact-row duplicate candidates across the full Parquet dataset using disk-backed hashes."""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from src.config import DATA_PATH, rooted


def count_duplicate_rows(path: Path, batch_size: int = 250_000) -> dict:
    parquet = pq.ParquetFile(path)
    rows = parquet.metadata.num_rows
    with tempfile.TemporaryDirectory(prefix="finguard-hashes-") as temp_dir:
        hash_path = Path(temp_dir) / "row_hashes.u64"
        hashes = np.memmap(hash_path, mode="w+", dtype=np.uint64, shape=(rows,))
        offset = 0
        for batch in parquet.iter_batches(batch_size=batch_size):
            frame = batch.to_pandas()
            batch_hashes = pd.util.hash_pandas_object(frame, index=False).to_numpy(dtype=np.uint64)
            hashes[offset:offset + len(batch_hashes)] = batch_hashes
            offset += len(batch_hashes)
        hashes.flush()
        ordered = np.sort(hashes)
        duplicates = int(np.count_nonzero(ordered[1:] == ordered[:-1]))
        del ordered, hashes
    return {"rows_checked": offset, "duplicate_hash_matches": duplicates,
            "method": "64-bit pandas row hashes, disk-backed before sort"}


if __name__ == "__main__":
    print(count_duplicate_rows(rooted(DATA_PATH)))
