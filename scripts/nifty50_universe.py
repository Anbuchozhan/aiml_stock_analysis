"""
Static reference data: 50 NSE (Nifty 50) symbols with their sector classification.
Used to (a) generate/seed the raw daily data and (b) power the sector-wise analysis.

In a real run of this project, this mapping is what the problem statement calls
"sector data shared as csv" -> we persist it as data/sector_data.csv and join it
onto the price data during analysis.
"""

NIFTY50 = {
    "RELIANCE": "Energy", "ONGC": "Energy", "BPCL": "Energy", "NTPC": "Energy", "POWERGRID": "Energy",
    "TCS": "IT", "INFY": "IT", "HCLTECH": "IT", "WIPRO": "IT", "TECHM": "IT",
    "HDFCBANK": "Financials", "ICICIBANK": "Financials", "KOTAKBANK": "Financials", "AXISBANK": "Financials",
    "SBIN": "Financials", "INDUSINDBK": "Financials", "BAJFINANCE": "Financials", "BAJAJFINSV": "Financials",
    "HDFCLIFE": "Financials", "SBILIFE": "Financials",
    "ITC": "FMCG", "HINDUNILVR": "FMCG", "NESTLEIND": "FMCG", "BRITANNIA": "FMCG", "TATACONSUM": "FMCG",
    "MARUTI": "Automobile", "TATAMOTORS": "Automobile", "M&M": "Automobile", "BAJAJ-AUTO": "Automobile",
    "EICHERMOT": "Automobile", "HEROMOTOCO": "Automobile",
    "SUNPHARMA": "Pharma", "DRREDDY": "Pharma", "CIPLA": "Pharma", "APOLLOHOSP": "Pharma", "DIVISLAB": "Pharma",
    "TATASTEEL": "Metals", "JSWSTEEL": "Metals", "HINDALCO": "Metals", "COALINDIA": "Metals",
    "ADANIENT": "Conglomerate", "ADANIPORTS": "Infrastructure", "LT": "Infrastructure", "ULTRACEMCO": "Cement",
    "GRASIM": "Cement", "SHREECEM": "Cement",
    "ASIANPAINT": "Consumer Durables", "TITAN": "Consumer Durables", "BHARTIARTL": "Telecom",
    "TRENT": "Retail",
}

assert len(NIFTY50) == 50, len(NIFTY50)

if __name__ == "__main__":
    print(f"{len(NIFTY50)} symbols loaded across {len(set(NIFTY50.values()))} sectors")
