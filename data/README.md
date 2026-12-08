# Local PaySim data

The raw PaySim file and processed Parquet are intentionally not stored in Git.

## Download and placement

1. Obtain the synthetic PaySim distribution from the [Kaggle dataset page](https://www.kaggle.com/datasets/ealaxi/paysim1). Kaggle access may require an account.
2. Review the source's current access, attribution and license terms. The root MIT license does not cover this dataset or any derived data. Do not redistribute the CSV, row-level data, aggregate exports or other derived artifacts until their terms have been confirmed.
3. Place the original file at:

   `data/raw/PS_20174392719_1491204439457_log.csv`

4. Run `python -m scripts.ingest`. The default processed output is `data/processed/transactions.parquet`.

The source file used for the verified project run contains 6,362,620 transactions and 11 columns. The resulting records are synthetic; account-like identifiers in the file do not represent real customers.

Use `PAYSIM_INPUT` and `FINGUARD_DATA` in a local `.env` file to select different paths. `.env` and data files are excluded by `.gitignore`; only this instruction file is intended to be published with the repository.

For dataset attribution, cite E. A. Lopez-Rojas, A. Elmir, and S. Axelsson, “PaySim: A financial mobile money simulator for fraud detection,” EMSS, 2016, and link to the [Kaggle PaySim dataset](https://www.kaggle.com/datasets/ealaxi/paysim1). The current Kaggle license and access terms must be checked directly before redistribution; if CC BY-SA 4.0 applies, provide attribution, identify changes, and meet its ShareAlike terms for covered adaptations. The [PaySim simulator repository](https://github.com/EdgarLopezPhD/PaySim) is separate simulator software (GPL-3.0); that license does not by itself determine the dataset's license. The root [MIT License](../LICENSE) covers only original FinGuard code, not PaySim or derived data.
