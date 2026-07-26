# Power BI dashboard notes

Power BI is a point-and-click tool, not a script, so this folder documents
what to build rather than shipping a binary `.pbix` (Power BI Desktop is
Windows-only and can't be produced headlessly here).

## Data source

Connect Power BI to either:
- **CSV**: `Get Data → Text/CSV`, point at each file in `data/csv/`, then
  `Append Queries` in Power Query to stack them into one table (add a
  custom column for `symbol` from the file name if using `Folder` source
  instead of picking files individually — `Get Data → Folder` on `data/csv`
  does this automatically).
- **SQL**: `Get Data → SQL Server/PostgreSQL/MySQL database`, point at the
  `stock_prices` and `sector_mapping` tables created by `load_to_db.py`.

## Suggested measures (DAX)

```
Daily Return = DIVIDE([Close] - CALCULATE([Close], DATEADD('Date'[date], -1, DAY)), 
                       CALCULATE([Close], DATEADD('Date'[date], -1, DAY)))

Yearly Return % =
VAR FirstClose = CALCULATE(MIN(stock_prices[close]), FIRSTDATE(stock_prices[date]))
VAR LastClose  = CALCULATE(MAX(stock_prices[close]), LASTDATE(stock_prices[date]))
RETURN DIVIDE(LastClose - FirstClose, FirstClose)

Volatility = STDEV.P(stock_prices[Daily Return])
```

## Suggested pages/visuals

1. **Overview** — cards for green/red stock count, avg price, avg volume;
   a bar chart of top 10 green and top 10 red stocks (yearly return %).
2. **Volatility** — bar chart, top 10 most volatile symbols.
3. **Cumulative Return** — line chart, top 5 performers over the year.
4. **Sector Performance** — bar chart of average yearly return by sector
   (join `stock_prices` to `sector_mapping` on `symbol`/`Symbol`).
5. **Correlation** — a matrix visual (or an R/Python visual embedding a
   seaborn heatmap) of closing-price correlation across symbols.
6. **Monthly Movers** — a slicer for month + a bar chart of that month's
   top 5 gainers/losers.

Export each page as an image for the written report if you don't have
Power BI Desktop available for the live evaluation.
