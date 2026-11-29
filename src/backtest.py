"""Monthly returns of the value portfolio and the benchmark.

Returns
    A futures position needs only margin, so the capital behind the
    portfolio is held as collateral and earns the three-month Treasury bill
    rate. Each month:
        return = T-bill return + sum of (weight x futures price change)
                 - transaction costs
    The weights are those set by the signal at the end of the previous month.

Costs
    Positions are reset to their target weights every month. Turnover is the
    sum of absolute changes in target weights, and costs are charged on it.
    Drift in weights within a month is small and is ignored.

Missing prices
    A contract without a price change in a month contributes nothing to that
    month's return.

Run from the repository root, after src/signals.py:
    python -m src.backtest
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def futures_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Monthly percentage change in each contract's price."""
    return prices.pct_change(fill_method=None)


def portfolio_returns(weights: pd.DataFrame, returns: pd.DataFrame, tbill: pd.Series,
                      cost_bps: float) -> pd.DataFrame:
    """Net monthly return and turnover of a portfolio with the given target weights."""
    held = weights.shift(1)  # weights set at the end of t-1 are held during t
    active = held.abs().sum(axis=1) > 0

    contribution = (held * returns.reindex_like(held)).fillna(0).sum(axis=1)
    turnover = held.fillna(0).diff().abs().sum(axis=1)
    turnover.iloc[0] = held.fillna(0).iloc[0].abs().sum()
    rf = tbill.reindex(held.index)

    net = rf + contribution - turnover * cost_bps / 10_000
    out = pd.DataFrame({"return": net, "turnover": turnover})
    out.loc[~active, "return"] = float("nan")  # no portfolio before the first signal
    return out


def equal_weight_long(prices: pd.DataFrame) -> pd.DataFrame:
    """Benchmark weights: an equal long position in every contract with a price."""
    has_price = prices.notna()
    return has_price.div(has_price.sum(axis=1), axis=0).fillna(0.0)


if __name__ == "__main__":
    from src.data import load_config
    from src.metrics import performance_table

    cfg = load_config()
    processed = Path(cfg["paths"]["processed"])
    read = lambda name: pd.read_csv(processed / name, index_col=0, parse_dates=True)  # noqa: E731

    prices = read("prices_monthly.csv")
    weights = read("positions_monthly.csv")
    tbill = read("tbill_monthly.csv")["tbill"]
    equity = read("equity_returns_monthly.csv")["sp500"]

    returns = futures_returns(prices)
    cost = cfg["costs"]["transaction_bps"]
    value = portfolio_returns(weights, returns, tbill, cost)
    benchmark = portfolio_returns(equal_weight_long(prices), returns, tbill, cost)

    start = cfg["sample"]["start"]
    results = pd.DataFrame({
        "value": value["return"],
        "benchmark": benchmark["return"],
        "S&P 500": equity,
        "value_turnover": value["turnover"],
    }).loc[start:]
    results.to_csv(processed / "backtest_returns_monthly.csv")

    table = performance_table(results[["value", "benchmark"]], tbill, equity)
    print(table.round(3).to_string())
