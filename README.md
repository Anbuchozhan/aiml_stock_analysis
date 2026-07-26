# Data-Driven Stock Analysis: Organizing, Cleaning & Visualizing Market Trends

A Nifty 50 stock performance dashboard built with Python, Pandas, SQL, and
Streamlit (with a Power BI companion report). Analyzes one year of daily
OHLCV data for all 50 Nifty stocks and surfaces top gainers/losers,
volatility, cumulative returns, sector performance, and price correlations.

## Problem statement

See the original brief for full detail. In short: turn a year of raw daily
YAML stock data into a cleaned SQL dataset, then answer five analytical
questions (volatility, cumulative return, sector performance, correlation,
monthly gainers/losers) through interactive dashboards.

## Project structure

```
stock_analysis/
├── data/
│   ├── yaml/<Month>/<date>.yaml   # raw daily data (source of truth)
│   ├── csv/<SYMBOL>.csv           # extracted, cleaned, per-symbol series
│   └── sector_data.csv            # symbol -> sector mapping
├── scripts/
│   ├── nifty50_universe.py        # symbol/sector reference data
│   ├── generate_sample_data.py    # synthetic data generator (see note below)
│   ├── yaml_to_csv.py             # Step 1: extraction & cleaning
│   ├── load_to_db.py              # Step 2: load into SQL (SQLite/Postgres/MySQL)
│   ├── analysis.py                # Step 3: all metrics (reused by app + report)
│   └── generate_report_charts.py  # Step 4: static PNG charts for the report
├── outputs/                       # generated charts (01_...png .. 06_...png)
├── streamlit_app.py                # Step 5: interactive dashboard
├── powerbi/                        # notes + the flat CSV Power BI reads
├── requirements.txt
└── README.md
```

## A note on the dataset

The original dataset is distributed as a Google Drive folder of YAML files
(one per trading day, grouped by month). `scripts/generate_sample_data.py`
synthesizes a dataset in that **exact same shape** so the pipeline runs
end-to-end without the drive folder. **To use the real data**: download it
and place the files at `data/yaml/<Month>/<date>.yaml` — nothing else in the
pipeline changes.

## How to run (full pipeline)

```bash
pip install -r requirements.txt

cd scripts
python generate_sample_data.py     # or: copy in the real dataset here instead
python yaml_to_csv.py              # -> data/csv/*.csv (50 files)
python load_to_db.py               # -> stock_data.db (SQLite by default)
python generate_report_charts.py   # -> outputs/*.png

cd ..
streamlit run streamlit_app.py     # interactive dashboard
```

To point `load_to_db.py` at PostgreSQL/MySQL instead of SQLite:

```bash
export STOCK_DB_URL="postgresql+psycopg2://user:pass@localhost:5432/stockdb"
python scripts/load_to_db.py
```

## Pipeline logic (what each stage does)

1. **Extraction (`yaml_to_csv.py`)** — reads every `data/yaml/<Month>/*.yaml`
   file (each a list of 50 per-symbol OHLCV records for that date), stacks
   them into one long DataFrame, cleans it (type coercion, drop nulls/dupes,
   drop rows with non-positive prices or `high < low`), then splits by
   `symbol` into 50 CSVs sorted by date.
2. **Loading (`load_to_db.py`)** — concatenates the 50 CSVs back into one
   tidy fact table `stock_prices(symbol, date, open, high, low, close,
   volume)` plus a `sector_mapping` lookup table, and writes both to SQL via
   SQLAlchemy (engine swappable between SQLite/Postgres/MySQL).
3. **Analysis (`analysis.py`)** — pure-pandas functions for every metric in
   the brief: yearly return leaderboard, market summary, volatility (std dev
   of daily returns), cumulative return, sector averages, closing-price
   correlation matrix, and monthly gainers/losers. Same functions power both
   the static charts and the live Streamlit app, so results are always
   consistent.
4. **Dashboard (`streamlit_app.py`)** — sidebar filters (sector, date range)
   recompute every metric live via `analysis.py`, six tabs cover the six
   required visualizations, top KPIs show the market summary.
5. **Power BI** — `data/csv` (or the SQL tables) can be connected directly
   as a data source; see `powerbi/README.md` for the recommended visuals.

## Key metrics — definitions

| Metric | Formula |
|---|---|
| Daily return | `(close_t - close_t-1) / close_t-1` |
| Yearly return | `(close_last - close_first) / close_first` |
| Volatility | standard deviation of daily returns over the period |
| Cumulative return | running product `∏(1 + daily_return) - 1` |
| Monthly return | `(close_last_of_month - close_first_of_month) / close_first_of_month` |
| Correlation | Pearson correlation of daily closing prices, `df.corr()` |

## Tech stack

Python, Pandas, NumPy, PyYAML, SQLAlchemy, SQLite/PostgreSQL/MySQL,
Matplotlib, Seaborn, Streamlit, Plotly, Power BI.

## Coding standards

Follows [PEP 8](https://www.python.org/dev/peps/pep-0008/): modules split by
pipeline stage, one responsibility per function, descriptive names, no
hard-coded paths outside the `data/`/`outputs/` conventions above.
