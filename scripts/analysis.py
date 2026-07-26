"""
analysis.py
------------
Step 3 of the pipeline: analysis functions used by both the standalone report
generator (run this file directly) and the Streamlit app (imported).

Every function takes/returns plain pandas DataFrames so it's easy to unit
test and to reuse across Streamlit, a Jupyter notebook, or Power BI's Python
data-source connector.
"""
import os
import glob
import pandas as pd
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
CSV_DIR = os.path.join(DATA_DIR, "csv")
SECTOR_CSV = os.path.join(DATA_DIR, "sector_data.csv")


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_all_prices() -> pd.DataFrame:
    """Long-format DataFrame: symbol, date, open, high, low, close, volume."""
    frames = []
    for fp in sorted(glob.glob(os.path.join(CSV_DIR, "*.csv"))):
        symbol = os.path.splitext(os.path.basename(fp))[0]
        df = pd.read_csv(fp, parse_dates=["date"])
        df.insert(0, "symbol", symbol)
        frames.append(df)
    if not frames:
        raise FileNotFoundError(f"No CSVs in {CSV_DIR}. Run yaml_to_csv.py first.")
    return pd.concat(frames, ignore_index=True).sort_values(["symbol", "date"])


def load_sector_map() -> pd.DataFrame:
    return pd.read_csv(SECTOR_CSV)


def add_daily_returns(df: pd.DataFrame) -> pd.DataFrame:
    """daily_return_t = (close_t - close_t-1) / close_t-1, computed per symbol."""
    df = df.sort_values(["symbol", "date"]).copy()
    df["daily_return"] = df.groupby("symbol")["close"].pct_change()
    return df


# ---------------------------------------------------------------------------
# 1. Key metrics: yearly return leaderboard + market summary
# ---------------------------------------------------------------------------
def yearly_return_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per symbol: first close, last close, yearly % return."""
    first_last = df.groupby("symbol")["close"].agg(first="first", last="last")
    first_last["yearly_return_pct"] = (first_last["last"] / first_last["first"] - 1) * 100
    return first_last.reset_index().sort_values("yearly_return_pct", ascending=False)


def top_green_stocks(ret_table: pd.DataFrame, n=10) -> pd.DataFrame:
    return ret_table.sort_values("yearly_return_pct", ascending=False).head(n)


def top_loss_stocks(ret_table: pd.DataFrame, n=10) -> pd.DataFrame:
    return ret_table.sort_values("yearly_return_pct", ascending=True).head(n)


def market_summary(df: pd.DataFrame, ret_table: pd.DataFrame) -> dict:
    green = int((ret_table["yearly_return_pct"] > 0).sum())
    red = int((ret_table["yearly_return_pct"] <= 0).sum())
    return {
        "green_stocks": green,
        "red_stocks": red,
        "avg_price": round(df["close"].mean(), 2),
        "avg_volume": int(df["volume"].mean()),
    }


# ---------------------------------------------------------------------------
# 2. Volatility analysis
# ---------------------------------------------------------------------------
def volatility_table(df_ret: pd.DataFrame) -> pd.DataFrame:
    """Std dev of daily returns per symbol -- proxy for annualised risk."""
    vol = df_ret.groupby("symbol")["daily_return"].std().reset_index()
    vol.columns = ["symbol", "volatility"]
    return vol.sort_values("volatility", ascending=False)


# ---------------------------------------------------------------------------
# 3. Cumulative return over time
# ---------------------------------------------------------------------------
def cumulative_returns(df_ret: pd.DataFrame) -> pd.DataFrame:
    """Running product of (1 + daily_return) - 1, per symbol, per date."""
    df_ret = df_ret.sort_values(["symbol", "date"]).copy()
    df_ret["cum_return"] = (
        df_ret.groupby("symbol")["daily_return"]
        .apply(lambda s: (1 + s.fillna(0)).cumprod() - 1)
        .reset_index(level=0, drop=True)
    )
    return df_ret


def top5_cumulative_series(df_cum: pd.DataFrame, ret_table: pd.DataFrame) -> pd.DataFrame:
    top5 = ret_table.head(5)["symbol"].tolist()
    return df_cum[df_cum["symbol"].isin(top5)][["symbol", "date", "cum_return"]]


# ---------------------------------------------------------------------------
# 4. Sector-wise performance
# ---------------------------------------------------------------------------
def sector_performance(ret_table: pd.DataFrame, sector_map: pd.DataFrame) -> pd.DataFrame:
    merged = ret_table.merge(sector_map, left_on="symbol", right_on="Symbol", how="left")
    return (
        merged.groupby("Sector")["yearly_return_pct"]
        .mean()
        .reset_index()
        .sort_values("yearly_return_pct", ascending=False)
    )


# ---------------------------------------------------------------------------
# 5. Stock price correlation
# ---------------------------------------------------------------------------
def correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Correlation of daily closing prices across symbols (wide pivot -> corr)."""
    wide = df.pivot(index="date", columns="symbol", values="close")
    return wide.corr()


# ---------------------------------------------------------------------------
# 6. Monthly top gainers / losers
# ---------------------------------------------------------------------------
def monthly_returns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["year_month"] = df["date"].dt.to_period("M")
    monthly = (
        df.groupby(["symbol", "year_month"])["close"]
        .agg(["first", "last"])
        .reset_index()
    )
    monthly["monthly_return_pct"] = (monthly["last"] / monthly["first"] - 1) * 100
    return monthly


def month_top_gainers_losers(monthly: pd.DataFrame, period, n=5):
    sub = monthly[monthly["year_month"] == period]
    gainers = sub.sort_values("monthly_return_pct", ascending=False).head(n)
    losers = sub.sort_values("monthly_return_pct", ascending=True).head(n)
    return gainers, losers


if __name__ == "__main__":
    df = add_daily_returns(load_all_prices())
    sector_map = load_sector_map()
    ret_table = yearly_return_table(df)

    print("=== Market summary ===")
    print(market_summary(df, ret_table))
    print("\n=== Top 5 green ===")
    print(top_green_stocks(ret_table, 5).to_string(index=False))
    print("\n=== Top 5 red ===")
    print(top_loss_stocks(ret_table, 5).to_string(index=False))
    print("\n=== Volatility top 5 ===")
    print(volatility_table(df).head(5).to_string(index=False))
    print("\n=== Sector performance ===")
    print(sector_performance(ret_table, sector_map).to_string(index=False))
