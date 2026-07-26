"""
generate_report_charts.py
---------------------------
Produces the five required visualizations as static PNGs in outputs/, so the
project report / Power BI storyboard has ready-made images even without
running Streamlit interactively.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

from analysis import (
    load_all_prices, load_sector_map, add_daily_returns, yearly_return_table,
    volatility_table, cumulative_returns, top5_cumulative_series,
    sector_performance, correlation_matrix, monthly_returns, month_top_gainers_losers,
)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")
os.makedirs(OUT_DIR, exist_ok=True)
sns.set_style("whitegrid")


def savefig(name):
    path = os.path.join(OUT_DIR, name)
    plt.tight_layout()
    plt.savefig(path, dpi=130)
    plt.close()
    print("saved", path)


def main():
    df = add_daily_returns(load_all_prices())
    sector_map = load_sector_map()
    ret_table = yearly_return_table(df)

    # 1. Top 10 green / red stocks
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    top_g = ret_table.head(10)
    top_l = ret_table.tail(10).sort_values("yearly_return_pct")
    axes[0].barh(top_g["symbol"], top_g["yearly_return_pct"], color="#2e7d32")
    axes[0].set_title("Top 10 Green Stocks (Yearly Return %)")
    axes[0].invert_yaxis()
    axes[1].barh(top_l["symbol"], top_l["yearly_return_pct"], color="#c62828")
    axes[1].set_title("Top 10 Loss Stocks (Yearly Return %)")
    axes[1].invert_yaxis()
    savefig("01_top10_green_red.png")

    # 2. Volatility - top 10 most volatile
    vol = volatility_table(df).head(10)
    plt.figure(figsize=(9, 5))
    plt.bar(vol["symbol"], vol["volatility"], color="#ef6c00")
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Std dev of daily returns")
    plt.title("Top 10 Most Volatile Stocks")
    savefig("02_volatility_top10.png")

    # 3. Cumulative return - top 5 performers
    df_cum = cumulative_returns(df)
    top5_series = top5_cumulative_series(df_cum, ret_table)
    plt.figure(figsize=(10, 5))
    for sym, g in top5_series.groupby("symbol"):
        plt.plot(g["date"], g["cum_return"] * 100, label=sym)
    plt.legend()
    plt.ylabel("Cumulative return (%)")
    plt.title("Cumulative Return - Top 5 Performing Stocks")
    savefig("03_cumulative_return_top5.png")

    # 4. Sector-wise average yearly return
    sec_perf = sector_performance(ret_table, sector_map)
    plt.figure(figsize=(10, 5))
    colors = ["#2e7d32" if v >= 0 else "#c62828" for v in sec_perf["yearly_return_pct"]]
    plt.bar(sec_perf["Sector"], sec_perf["yearly_return_pct"], color=colors)
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Average yearly return (%)")
    plt.title("Average Yearly Return by Sector")
    savefig("04_sector_performance.png")

    # 5. Correlation heatmap
    corr = correlation_matrix(df)
    plt.figure(figsize=(14, 12))
    sns.heatmap(corr, cmap="RdYlGn", center=0, square=True,
                xticklabels=True, yticklabels=True, cbar_kws={"shrink": 0.6})
    plt.title("Stock Price Correlation Heatmap (Closing Prices)")
    savefig("05_correlation_heatmap.png")

    # 6. Monthly top 5 gainers/losers - one grid image, 12 months
    monthly = monthly_returns(df)
    periods = sorted(monthly["year_month"].unique())
    fig, axes = plt.subplots(4, 3, figsize=(16, 18))
    for ax, period in zip(axes.flat, periods):
        gainers, losers = month_top_gainers_losers(monthly, period, n=5)
        combo = pd.concat([
            gainers[["symbol", "monthly_return_pct"]].assign(kind="Gainer"),
            losers[["symbol", "monthly_return_pct"]].assign(kind="Loser"),
        ], ignore_index=True)
        colors = ["#2e7d32" if k == "Gainer" else "#c62828" for k in combo["kind"]]
        ax.barh(combo["symbol"], combo["monthly_return_pct"], color=colors)
        ax.set_title(str(period))
        ax.invert_yaxis()
    plt.suptitle("Top 5 Gainers & Losers by Month", y=1.0, fontsize=16)
    savefig("06_monthly_gainers_losers.png")


if __name__ == "__main__":
    main()
