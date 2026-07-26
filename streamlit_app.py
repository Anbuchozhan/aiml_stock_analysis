"""
streamlit_app.py
------------------
Interactive Stock Performance Dashboard (Nifty 50).

Run:  streamlit run streamlit_app.py
Expects the pipeline to have already been run once:
    python scripts/generate_sample_data.py   # or drop in the real dataset
    python scripts/yaml_to_csv.py
    python scripts/load_to_db.py             # optional, app also reads CSV directly
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from analysis import (
    load_all_prices, load_sector_map, add_daily_returns, yearly_return_table,
    top_green_stocks, top_loss_stocks, market_summary, volatility_table,
    cumulative_returns, top5_cumulative_series, sector_performance,
    correlation_matrix, monthly_returns, month_top_gainers_losers,
)

st.set_page_config(page_title="Nifty 50 Stock Performance Dashboard", layout="wide")


@st.cache_data
def get_data():
    df = add_daily_returns(load_all_prices())
    sector_map = load_sector_map()
    ret_table = yearly_return_table(df)
    return df, sector_map, ret_table


st.title("📈 Nifty 50 Stock Performance Dashboard")
st.caption("Data-driven stock analysis: organizing, cleaning, and visualizing market trends")

try:
    df, sector_map, ret_table = get_data()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
sectors = ["All"] + sorted(sector_map["Sector"].unique().tolist())
sector_choice = st.sidebar.selectbox("Sector", sectors)
date_min, date_max = df["date"].min(), df["date"].max()
date_range = st.sidebar.date_input("Date range", (date_min, date_max),
                                    min_value=date_min, max_value=date_max)

filtered = df.copy()
if sector_choice != "All":
    keep_symbols = sector_map[sector_map["Sector"] == sector_choice]["Symbol"]
    filtered = filtered[filtered["symbol"].isin(keep_symbols)]
if isinstance(date_range, tuple) and len(date_range) == 2:
    filtered = filtered[
        (filtered["date"] >= pd.Timestamp(date_range[0])) &
        (filtered["date"] <= pd.Timestamp(date_range[1]))
    ]

ret_table_f = yearly_return_table(filtered)

# ---------------------------------------------------------------------------
# Market summary KPIs
# ---------------------------------------------------------------------------
summary = market_summary(filtered, ret_table_f)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Green stocks", summary["green_stocks"])
c2.metric("Red stocks", summary["red_stocks"])
c3.metric("Avg. close price (₹)", f"{summary['avg_price']:,}")
c4.metric("Avg. daily volume", f"{summary['avg_volume']:,}")

st.divider()

# ---------------------------------------------------------------------------
# Tabs for each required analysis
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Top Gainers/Losers", "Volatility", "Cumulative Return",
    "Sector Performance", "Correlation", "Monthly Gainers/Losers",
])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top 10 Green Stocks")
        top_g = top_green_stocks(ret_table_f, 10)
        fig = px.bar(top_g, x="yearly_return_pct", y="symbol", orientation="h",
                      color_discrete_sequence=["#2e7d32"])
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.subheader("Top 10 Loss Stocks")
        top_l = top_loss_stocks(ret_table_f, 10)
        fig = px.bar(top_l, x="yearly_return_pct", y="symbol", orientation="h",
                      color_discrete_sequence=["#c62828"])
        fig.update_yaxes(categoryorder="total descending")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Top 10 Most Volatile Stocks (std dev of daily returns)")
    vol = volatility_table(filtered).head(10)
    fig = px.bar(vol, x="symbol", y="volatility", color_discrete_sequence=["#ef6c00"])
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Higher bars = higher day-to-day price swings = higher risk.")

with tab3:
    st.subheader("Cumulative Return - Top 5 Performing Stocks")
    df_cum = cumulative_returns(filtered)
    top5_series = top5_cumulative_series(df_cum, ret_table_f)
    fig = px.line(top5_series, x="date", y="cum_return", color="symbol")
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("Average Yearly Return by Sector")
    sec_perf = sector_performance(ret_table_f, sector_map)
    fig = px.bar(sec_perf, x="Sector", y="yearly_return_pct",
                  color="yearly_return_pct", color_continuous_scale="RdYlGn")
    st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.subheader("Stock Price Correlation Heatmap")
    corr = correlation_matrix(filtered)
    fig = px.imshow(corr, color_continuous_scale="RdYlGn", zmin=-1, zmax=1, aspect="auto")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Darker green = closing prices moved together; darker red = moved oppositely.")

with tab6:
    st.subheader("Top 5 Gainers & Losers by Month")
    monthly = monthly_returns(filtered)
    periods = sorted(monthly["year_month"].unique())
    period_choice = st.select_slider("Month", options=periods, value=periods[0],
                                      format_func=str)
    gainers, losers = month_top_gainers_losers(monthly, period_choice, n=5)
    colg, coll = st.columns(2)
    with colg:
        st.markdown("**Top 5 Gainers**")
        fig = px.bar(gainers, x="monthly_return_pct", y="symbol", orientation="h",
                      color_discrete_sequence=["#2e7d32"])
        st.plotly_chart(fig, use_container_width=True)
    with coll:
        st.markdown("**Top 5 Losers**")
        fig = px.bar(losers, x="monthly_return_pct", y="symbol", orientation="h",
                      color_discrete_sequence=["#c62828"])
        st.plotly_chart(fig, use_container_width=True)

st.divider()
st.caption("Data-Driven Stock Analysis project | Streamlit + Pandas + SQL")
