"""
generate_sample_data.py
------------------------
STAND-IN FOR THE ORIGINAL DATASET.

The real project ships a Google Drive folder of YAML files, one file per
trading day, grouped into month folders (Jan .. Dec), where each file holds
that day's OHLCV record for every Nifty 50 symbol. That drive folder isn't
reachable from this environment, so this script *synthesizes* a dataset in
the exact same shape using a geometric-Brownian-motion price path per stock
(realistic drift + volatility per sector). This lets every downstream step
(extraction, cleaning, SQL load, analysis, dashboard) run end-to-end.

>>> Swap-in instruction for the real submission <<<
Download the actual dataset from the Drive link in the problem statement and
place it at data/yaml/<Month>/<YYYY-MM-DD>.yaml in the same structure this
script produces. Nothing else in the pipeline needs to change.

Output: data/yaml/<MonthName>/<YYYY-MM-DD>.yaml
        data/sector_data.csv
"""
import os
import random
import datetime as dt
import numpy as np
import yaml

from nifty50_universe import NIFTY50

random.seed(42)
np.random.seed(42)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "yaml")
SECTOR_CSV = os.path.join(os.path.dirname(__file__), "..", "data", "sector_data.csv")

START_DATE = dt.date(2024, 1, 1)
END_DATE = dt.date(2024, 12, 31)

# Sector-level annualized drift/vol assumptions (kept modest & varied so the
# analysis produces a believable spread of green/red stocks).
SECTOR_PROFILE = {
    "Energy":            (0.10, 0.22), "IT":              (0.14, 0.20),
    "Financials":        (0.16, 0.24), "FMCG":            (0.09, 0.14),
    "Automobile":        (0.20, 0.28), "Pharma":          (0.12, 0.18),
    "Metals":            (0.05, 0.30), "Conglomerate":    (0.18, 0.32),
    "Infrastructure":    (0.15, 0.24), "Cement":          (0.08, 0.20),
    "Consumer Durables": (0.13, 0.22), "Telecom":         (0.11, 0.19),
    "Chemicals":         (0.06, 0.26), "Industrials":     (0.17, 0.23),
    "Retail":            (0.22, 0.27),
}


def business_days(start, end):
    d = start
    while d <= end:
        if d.weekday() < 5:  # Mon-Fri
            yield d
        d += dt.timedelta(days=1)


def simulate_prices(symbol, sector, n_days, base_price):
    mu, sigma = SECTOR_PROFILE[sector]
    dt_frac = 1 / 252
    daily_mu = mu * dt_frac
    daily_sigma = sigma * np.sqrt(dt_frac)
    shocks = np.random.normal(daily_mu, daily_sigma, n_days)
    # small stock-specific idiosyncratic noise so correlated-but-not-identical
    shocks += np.random.normal(0, daily_sigma * 0.3, n_days)
    log_path = np.cumsum(shocks)
    close = base_price * np.exp(log_path)
    return close


def main():
    days = list(business_days(START_DATE, END_DATE))
    symbols = list(NIFTY50.keys())

    # Assign each stock a plausible starting price (INR)
    base_prices = {s: random.uniform(150, 4000) for s in symbols}

    close_paths = {
        s: simulate_prices(s, NIFTY50[s], len(days), base_prices[s]) for s in symbols
    }

    # Build day -> list[record] and write one YAML per day
    os.makedirs(OUT_DIR, exist_ok=True)
    prev_close = {s: base_prices[s] for s in symbols}

    for i, d in enumerate(days):
        month_name = d.strftime("%B")
        month_dir = os.path.join(OUT_DIR, month_name)
        os.makedirs(month_dir, exist_ok=True)

        records = []
        for s in symbols:
            c = float(close_paths[s][i])
            o_gap = np.random.normal(0, 0.003)
            o = prev_close[s] * (1 + o_gap)
            hi = max(o, c) * (1 + abs(np.random.normal(0, 0.006)))
            lo = min(o, c) * (1 - abs(np.random.normal(0, 0.006)))
            vol = int(np.random.lognormal(mean=14.2, sigma=0.5))
            records.append({
                "Ticker": f"{s}.NS",
                "date": d.isoformat(),
                "month": month_name,
                "open": round(o, 2),
                "high": round(hi, 2),
                "low": round(lo, 2),
                "close": round(c, 2),
                "volume": vol,
            })
            prev_close[s] = c

        fname = os.path.join(month_dir, f"{d.isoformat()}.yaml")
        with open(fname, "w") as f:
            yaml.safe_dump(records, f, sort_keys=False)

    # Sector reference CSV (the "sector data shared as csv" from the brief)
    with open(SECTOR_CSV, "w") as f:
        f.write("Symbol,Sector\n")
        for s, sec in NIFTY50.items():
            f.write(f"{s},{sec}\n")

    print(f"Wrote {len(days)} daily YAML files x {len(symbols)} symbols to {OUT_DIR}")
    print(f"Wrote sector mapping to {SECTOR_CSV}")


if __name__ == "__main__":
    main()
