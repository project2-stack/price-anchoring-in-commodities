"""Download, cache, and clean the data used by the commodity portfolio.

Two sources are used:
    - Yahoo Finance continuous futures (front-month) for prices
    - FRED for the three-month Treasury bill rate and the sentiment inputs

Raw downloads are cached in data/raw/ so that every later run uses the same
data. Month-end series are written to data/processed/.

Run from the repository root:
    python -m src.data
"""
from __future__ import annotations

import io
import time
from pathlib import Path

import pandas as pd
import requests
import yaml

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def load_config(path: str | Path = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


# --------------------------------------------------------------------------
# Raw downloads
# --------------------------------------------------------------------------

def fetch_fred(series_id: str, raw_dir: str | Path, refresh: bool = False) -> pd.Series:
    """One FRED series as a float Series indexed by date. No API key needed."""
    cache = Path(raw_dir) / f"fred_{series_id}.csv"
    if cache.exists() and not refresh:
        text = cache.read_text()
    else:
        resp = requests.get(FRED_URL.format(series_id), timeout=60)
        resp.raise_for_status()
        text = resp.text
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(text)
    df = pd.read_csv(io.StringIO(text))
    date_col = df.columns[0]  # FRED uses "DATE" or "observation_date"
    values = pd.to_numeric(df[series_id], errors="coerce")  # "." marks missing
    values.index = pd.to_datetime(df[date_col])
    return values.dropna().rename(series_id)


def download_close(ticker: str, start: str, end: str | None,
                   attempts: int = 4) -> pd.Series:
    """Daily closing prices for one ticker, retrying if Yahoo Finance refuses.

    Yahoo Finance sometimes limits requests from shared servers such as
    GitHub's. yfinance then returns an empty table without raising an error,
    so an empty result is treated as a failure and retried after a pause.
    """
    import yfinance as yf

    for attempt in range(1, attempts + 1):
        try:
            hist = yf.Ticker(ticker).history(start=start, end=end, auto_adjust=False)
        except Exception as err:  # network errors and rate limits
            print(f"  {ticker}: attempt {attempt} failed ({err})")
            hist = pd.DataFrame()
        if not hist.empty and "Close" in hist:
            close = hist["Close"]
            close.index = pd.to_datetime(close.index).tz_localize(None).normalize()
            return close.rename(ticker)
        time.sleep(10 * attempt)
    return pd.Series(dtype=float, name=ticker)


def fetch_futures(contracts: dict[str, str], start: str, end: str | None,
                  raw_dir: str | Path, refresh: bool = False,
                  cache_name: str = "futures_daily.csv") -> pd.DataFrame:
    """Daily closing prices, one column per name in `contracts`.

    Raises an error if any ticker returns no data, so that a failed download
    stops the pipeline at this step and is not discovered later.
    """
    cache = Path(raw_dir) / cache_name
    if cache.exists() and not refresh:
        prices = pd.read_csv(cache, index_col=0, parse_dates=True)
        if set(contracts) <= set(prices.columns) and prices[list(contracts)].notna().any().all():
            return prices[list(contracts)]

    columns = {}
    for name, ticker in contracts.items():
        close = download_close(ticker, start, end)
        if close.empty:
            continue
        columns[name] = close
        print(f"  {name} ({ticker}): {close.index.min():%Y-%m-%d} to "
              f"{close.index.max():%Y-%m-%d}, {len(close)} days")

    missing = [f"{n} ({t})" for n, t in contracts.items() if n not in columns]
    if missing:
        raise RuntimeError(
            "No data returned for: " + ", ".join(missing) + ". Yahoo Finance may be "
            "limiting requests. Wait a few minutes and run the workflow again.")

    prices = pd.DataFrame(columns).sort_index()
    cache.parent.mkdir(parents=True, exist_ok=True)
    prices.to_csv(cache)
    return prices


# --------------------------------------------------------------------------
# Cleaning
# --------------------------------------------------------------------------

def clean_prices(daily: pd.DataFrame) -> pd.DataFrame:
    """Remove non-positive prices and resample to month-end.

    The front-month WTI contract settled below zero on 20 April 2020. The
    value signal uses logarithms, so non-positive prices are treated as
    missing. The month-end price for April 2020 is unaffected, since the
    contract had returned to a positive price by 30 April.
    """
    daily = daily.where(daily > 0)
    return daily.resample("ME").last()


def monthly_tbill(daily_rate: pd.Series) -> pd.Series:
    """Monthly return on collateral from the annualised T-bill rate (percent)."""
    return (daily_rate.resample("ME").last() / 100 / 12).rename("tbill")


def monthly_sentiment_inputs(consumer: pd.Series, vix: pd.Series) -> pd.DataFrame:
    """Month-end consumer sentiment and the monthly average of the VIX."""
    return pd.concat({
        "consumer_sentiment": consumer.resample("ME").last(),
        "vix": vix.resample("ME").mean(),
    }, axis=1)


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------

def build_dataset(cfg: dict, refresh: bool = False) -> dict[str, pd.DataFrame]:
    raw_dir = cfg["paths"]["raw"]
    start = cfg["sample"]["price_start"]
    end = cfg["sample"]["end"]

    daily = fetch_futures(cfg["contracts"], start, end, raw_dir, refresh)
    prices = clean_prices(daily)

    tbill = monthly_tbill(fetch_fred(cfg["collateral_rate"], raw_dir, refresh))

    series = cfg["sentiment"]["fred_series"]
    sentiment_inputs = monthly_sentiment_inputs(
        fetch_fred(series["consumer_sentiment"], raw_dir, refresh),
        fetch_fred(series["vix"], raw_dir, refresh),
    )
    # The S&P 500 is used only to measure how closely the portfolio moves
    # with equities, so a price series without dividends is sufficient.
    equity = fetch_futures({"sp500": cfg["equity_index"]}, start, end, raw_dir,
                           refresh, cache_name="equity_daily.csv")
    equity_returns = equity.resample("ME").last().pct_change(fill_method=None)

    return {"prices": prices, "tbill": tbill.to_frame(),
            "sentiment_inputs": sentiment_inputs, "equity_returns": equity_returns}


def save_dataset(data: dict[str, pd.DataFrame], processed_dir: str | Path) -> None:
    out = Path(processed_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in data.items():
        frame.to_csv(out / f"{name}_monthly.csv")


if __name__ == "__main__":
    config = load_config()
    dataset = build_dataset(config)
    save_dataset(dataset, config["paths"]["processed"])
    for name, frame in dataset.items():
        valid = frame.dropna(how="all")
        print(f"{name}: {valid.index.min():%Y-%m} to {valid.index.max():%Y-%m}, "
              f"{frame.shape[1]} columns")
