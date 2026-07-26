"""
yaml_to_csv.py
---------------
Step 1 of the pipeline: Data Extraction & Transformation.

Reads every daily YAML file under data/yaml/<Month>/<date>.yaml (each file is
a list of per-symbol OHLCV records for that day), regroups the records by
stock symbol instead of by date, and writes one CSV per symbol to
data/csv/<SYMBOL>.csv sorted chronologically.

This mirrors the brief exactly: "extract this data from the YAML file and
transform it into a CSV format, organized by symbols" -> 50 CSV files.
"""
import os
import glob
import yaml
import pandas as pd

YAML_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "yaml")
CSV_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "csv")


def load_all_records():
    records = []
    pattern = os.path.join(YAML_DIR, "*", "*.yaml")
    files = sorted(glob.glob(pattern))
    if not files:
        raise FileNotFoundError(
            f"No YAML files found under {YAML_DIR}. "
            "Run generate_sample_data.py first, or drop the real dataset in place."
        )
    for fp in files:
        with open(fp, "r") as f:
            day_records = yaml.safe_load(f)
        records.extend(day_records)
    return records


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Basic data-quality pass: correct types, drop duplicates/nulls, sort."""
    df = df.copy()
    df["symbol"] = df["Ticker"].str.replace(".NS", "", regex=False)
    df["date"] = pd.to_datetime(df["date"])
    numeric_cols = ["open", "high", "low", "close", "volume"]
    for c in numeric_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["symbol", "date"] + numeric_cols)
    df = df.drop_duplicates(subset=["symbol", "date"])
    # Sanity filter: prices/volume must be positive; high >= low
    df = df[(df[numeric_cols] > 0).all(axis=1)]
    df = df[df["high"] >= df["low"]]
    after = len(df)
    if before != after:
        print(f"  cleaned {before - after} bad/duplicate rows")

    return df.sort_values("date").reset_index(drop=True)


def main():
    os.makedirs(CSV_DIR, exist_ok=True)
    records = load_all_records()
    df_all = pd.DataFrame(records)
    df_all = clean(df_all)

    symbols = sorted(df_all["symbol"].unique())
    for sym in symbols:
        sub = df_all[df_all["symbol"] == sym][
            ["date", "open", "high", "low", "close", "volume"]
        ]
        sub.to_csv(os.path.join(CSV_DIR, f"{sym}.csv"), index=False)

    print(f"Extracted {len(symbols)} symbol CSVs to {CSV_DIR} "
          f"({len(df_all)} total rows, {df_all['date'].min().date()} to {df_all['date'].max().date()})")


if __name__ == "__main__":
    main()
