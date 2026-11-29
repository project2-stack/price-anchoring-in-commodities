"""Offline tests for the backtest and metrics. Run with: python -m pytest"""
import numpy as np
import pandas as pd
import pytest

from src.backtest import equal_weight_long, futures_returns, portfolio_returns
from src.metrics import annual_return, max_drawdown

MONTHS = pd.date_range("2020-01-31", periods=4, freq="ME")


def test_weights_apply_to_the_following_month():
    returns = pd.DataFrame({"X": [0.0, 0.10, 0.20, 0.30]}, index=MONTHS)
    weights = pd.DataFrame({"X": [1.0, 1.0, 0.0, 0.0]}, index=MONTHS)
    out = portfolio_returns(weights, returns, pd.Series(0.0, index=MONTHS), cost_bps=0)
    # The weight set at the end of month 1 earns month 2's return, and so on.
    assert np.isnan(out["return"].iloc[0])
    assert out["return"].iloc[1] == pytest.approx(0.10)
    assert out["return"].iloc[2] == pytest.approx(0.20)
    assert np.isnan(out["return"].iloc[3])  # no position held in month 4


def test_collateral_earns_the_tbill_rate_and_costs_are_charged():
    returns = pd.DataFrame({"X": 0.0, "Y": 0.0}, index=MONTHS)
    weights = pd.DataFrame({"X": [1.0, -1.0, -1.0, -1.0], "Y": [-1.0, 1.0, 1.0, 1.0]},
                           index=MONTHS)
    tbill = pd.Series(0.002, index=MONTHS)
    out = portfolio_returns(weights, returns, tbill, cost_bps=10)
    assert out["turnover"].iloc[1] == pytest.approx(2.0)  # first position: |1| + |-1|
    assert out["return"].iloc[1] == pytest.approx(0.002 - 2.0 * 0.001)
    assert out["turnover"].iloc[2] == pytest.approx(4.0)  # both positions reversed
    assert out["return"].iloc[3] == pytest.approx(0.002)  # unchanged: no cost


def test_long_short_profits_when_cheap_beats_expensive():
    returns = pd.DataFrame({"cheap": [0.0, 0.05], "dear": [0.0, -0.05]}, index=MONTHS[:2])
    weights = pd.DataFrame({"cheap": [1.0, 1.0], "dear": [-1.0, -1.0]}, index=MONTHS[:2])
    out = portfolio_returns(weights, returns, pd.Series(0.0, index=MONTHS[:2]), cost_bps=0)
    assert out["return"].iloc[1] == pytest.approx(0.10)


def test_benchmark_weights_and_returns():
    prices = pd.DataFrame({"X": [100.0, 110.0], "Y": [np.nan, 50.0]}, index=MONTHS[:2])
    w = equal_weight_long(prices)
    assert list(w.iloc[0]) == [1.0, 0.0]
    assert list(w.iloc[1]) == [0.5, 0.5]
    assert futures_returns(prices)["X"].iloc[1] == pytest.approx(0.10)


def test_metrics():
    r = pd.Series([0.10, -0.50, 0.20], index=MONTHS[:3])
    assert max_drawdown(r) == pytest.approx(-0.50)
    assert annual_return(pd.Series([0.01] * 12)) == pytest.approx(1.01 ** 12 - 1)
