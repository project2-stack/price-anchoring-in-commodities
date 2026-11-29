# Data

This folder is filled by the code and is not tracked by Git, apart from this file and the placeholder `.gitkeep` files. The data belongs to its providers, and anyone can recreate it by running the pipeline described in the main README.

## raw/

Downloads, cached so that every later run uses the same data.

| File | Created by | Contents |
|---|---|---|
| `futures_daily.csv` | `src.data` | Daily closing prices of the futures contracts |
| `equity_daily.csv` | `src.data` | Daily closing prices of SPY (S&P 500) |
| `fred_*.csv` | `src.data` | Treasury bill rate, consumer sentiment, and VIX from FRED |

## processed/

| File | Created by | Contents |
|---|---|---|
| `prices_monthly.csv` | `src.data` | Month-end futures prices |
| `tbill_monthly.csv` | `src.data` | Monthly Treasury bill return on collateral |
| `equity_returns_monthly.csv` | `src.data` | Monthly S&P 500 returns |
| `sentiment_inputs_monthly.csv` | `src.data` | Monthly consumer sentiment and VIX |
| `sentiment_index_monthly.csv` | `src.sentiment` | Sentiment index and regime labels |
| `value_signal_monthly.csv` | `src.signals` | Five-year value signal for each contract |
| `positions_monthly.csv` | `src.signals` | Portfolio weights set at each month end |
| `backtest_returns_monthly.csv` | `src.backtest` | Monthly returns of the value portfolio, the benchmark, and the S&P 500 |
