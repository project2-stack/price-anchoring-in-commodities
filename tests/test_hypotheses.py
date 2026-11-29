"""Offline tests for the hypothesis calculations. Run with: python -m pytest"""
import numpy as np
import pandas as pd

from src.hypotheses import returns_by_regime, run_h1, run_h2, to_markdown

MONTHS = pd.date_range("2010-01-31", periods=180, freq="ME")
RNG = np.random.default_rng(0)


def make_returns(value_mean: float) -> pd.DataFrame:
    return pd.DataFrame({"value": value_mean + RNG.normal(0, 0.02, 180),
                         "benchmark": RNG.normal(0, 0.03, 180)}, index=MONTHS)


def test_h1_detects_a_positive_excess_return():
    result = run_h1(make_returns(0.01), pd.Series(0.0, index=MONTHS))
    assert result.loc["value", "excess_return_annual"] > 0
    assert result.loc["value", "t"] > 2


def test_h2_detects_higher_returns_after_low_sentiment():
    regime = pd.Series(np.tile(["low", "mid", "high"], 60), index=MONTHS, name="prior_regime")
    returns = make_returns(0.0)
    returns.loc[regime == "low", "value"] += 0.02
    result = run_h2(returns, pd.Series(0.0, index=MONTHS), regime)
    assert result["difference_annual"].iloc[0] > 0
    assert result["t"].iloc[0] > 2
    table = returns_by_regime(returns, pd.Series(0.0, index=MONTHS), regime)
    assert list(table.index) == ["low", "mid", "high"]
    assert table.loc["low", "value"] > table.loc["high", "value"]


def test_markdown_table():
    assert "| row | 0.123 |" in to_markdown(pd.DataFrame({"x": [0.12345]}, index=["row"]))
