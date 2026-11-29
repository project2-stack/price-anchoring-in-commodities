"""The five-year value signal and the positions it implies.

Signal
    For each contract and month t:
        value = log( average price over months t-66 to t-54 / price at t )
    The average covers the year centred on the point five years earlier,
    following Asness, Moskowitz, and Pedersen (2013). Averaging over a year
    keeps a single unusual month from deciding the signal. A high value means
    the contract is cheap relative to its long-run level.

Positions
    Each month, contracts are ranked by the signal. The portfolio takes an
    equal-weighted long position in the cheapest contracts and an
    equal-weighted short position in the most expensive. The signal at the
    end of month t sets the position held during month t+1; the backtest
    applies this one-month lag.

Run from the repository root, after src/data.py:
    python -m src.signals
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def value_signal(prices: pd.DataFrame, lookback_years: int = 5,
                 window_months: int = 6) -> pd.DataFrame:
    """Log of the average past price around the lookback point over today's price."""
    centre = 12 * lookback_years
    far, near = centre + window_months, centre - window_months
    span = far - near + 1
    # The rolling mean ending at t-near covers months t-far to t-near.
    past_average = prices.rolling(span, min_periods=span).mean().shift(near)
    return np.log(past_average / prices)


def positions(signal: pd.DataFrame, n_long: int, n_short: int) -> pd.DataFrame:
    """Portfolio weights: +1/n_long for the cheapest, -1/n_short for the most expensive.

    A month in which fewer than n_long + n_short contracts have a signal gets
    zero weights, since the portfolio cannot be formed as designed.
    """
    weights = pd.DataFrame(0.0, index=signal.index, columns=signal.columns)
    for date, row in signal.iterrows():
        valid = row.dropna()
        if len(valid) < n_long + n_short:
            continue
        ranked = valid.sort_values(ascending=False)  # cheapest first
        weights.loc[date, ranked.index[:n_long]] = 1.0 / n_long
        weights.loc[date, ranked.index[-n_short:]] = -1.0 / n_short
    return weights


if __name__ == "__main__":
    from src.data import load_config

    cfg = load_config()
    processed = Path(cfg["paths"]["processed"])
    prices = pd.read_csv(processed / "prices_monthly.csv", index_col=0, parse_dates=True)

    s_cfg, p_cfg = cfg["signal"], cfg["portfolio"]
    signal = value_signal(prices, s_cfg["lookback_years"], s_cfg["window_months"])
    weights = positions(signal, p_cfg["n_long"], p_cfg["n_short"])

    signal.to_csv(processed / "value_signal_monthly.csv")
    weights.to_csv(processed / "positions_monthly.csv")

    full = weights[(weights != 0).any(axis=1)]
    if full.empty:
        coverage = signal.notna().sum().to_string()
        raise RuntimeError(
            "No month has a signal for enough contracts to form the portfolio. "
            "Months with a signal, by contract:\n" + coverage)
    latest = signal.dropna(how="all").index.max()
    print(f"First month with a full portfolio: {full.index.min():%Y-%m}")
    print(f"Signal and position at {latest:%Y-%m}:")
    print(pd.DataFrame({"signal": signal.loc[latest], "weight": weights.loc[latest]})
          .sort_values("signal", ascending=False).round(3).to_string())
