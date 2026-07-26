"""
load_to_db.py
--------------
Step 2 of the pipeline: load the cleaned, per-symbol CSVs into a SQL database.

Uses SQLAlchemy so the exact same code targets SQLite (zero-config, used here
for a portable/demo-able submission) or MySQL/PostgreSQL in production -- only
the connection string changes:

    SQLite (this script):  sqlite:///stock_data.db
    PostgreSQL:             postgresql+psycopg2://user:pass@host:5432/dbname
    MySQL:                  mysql+pymysql://user:pass@host:3306/dbname

Schema: a single long/tidy table `stock_prices(symbol, date, open, high, low,
close, volume)` -- this is deliberately denormalized (one fact table) because
every downstream query in this project is a group-by on symbol and/or date,
which a single indexed table handles efficiently without joins.
"""
import os
import glob
import pandas as pd
from sqlalchemy import create_engine, text

CSV_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "csv")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "stock_data.db")
DB_URL = os.environ.get("STOCK_DB_URL", f"sqlite:///{DB_PATH}")


def main():
    engine = create_engine(DB_URL)

    frames = []
    for fp in sorted(glob.glob(os.path.join(CSV_DIR, "*.csv"))):
        symbol = os.path.splitext(os.path.basename(fp))[0]
        df = pd.read_csv(fp, parse_dates=["date"])
        df.insert(0, "symbol", symbol)
        frames.append(df)

    if not frames:
        raise FileNotFoundError(f"No CSVs found in {CSV_DIR}. Run yaml_to_csv.py first.")

    full = pd.concat(frames, ignore_index=True)
    full.to_sql("stock_prices", engine, if_exists="replace", index=False)

    sector_csv = os.path.join(os.path.dirname(__file__), "..", "data", "sector_data.csv")
    sector_df = pd.read_csv(sector_csv)
    sector_df.to_sql("sector_mapping", engine, if_exists="replace", index=False)

    with engine.connect() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_symbol_date ON stock_prices(symbol, date)"))
        conn.commit()
        n_rows = conn.execute(text("SELECT COUNT(*) FROM stock_prices")).scalar()
        n_symbols = conn.execute(text("SELECT COUNT(DISTINCT symbol) FROM stock_prices")).scalar()

    print(f"Loaded {n_rows} rows across {n_symbols} symbols into {DB_URL}")
    print("Tables: stock_prices(symbol, date, open, high, low, close, volume), "
          "sector_mapping(Symbol, Sector)")


if __name__ == "__main__":
    main()
