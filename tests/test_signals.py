"""Offline tests for the value signal and positions. Run with: python -m pytest"""
import numpy as np
import pandas as pd
import pytest

from src.signals import positions, value_signal

MONTHS = pd.date_range("2000-01-31", periods=90, freq="ME")


def test_signal_compares_today_with_the_year_around_five_years_ago():
    prices = pd.DataFrame({"X": 100.0}, index=MONTHS)
    prices.iloc[-1] = 50.0  # the price halves in the latest month
    signal = value_signal(prices)
    # Months t-66 to t-54 all have a price of 100, so the signal is log(100 / 50).
    assert signal["X"].iloc[-1] == pytest.approx(np.log(2))
    # The first signal needs 66 months of history.
    assert signal["X"].first_valid_index() == MONTHS[66]


def test_signal_uses_only_past_prices():
    rng = np.random.default_rng(0)
    prices = pd.DataFrame({"X": np.exp(rng.normal(0, 0.05, 90).cumsum())}, index=MONTHS)
    full = value_signal(prices)
    truncated = value_signal(prices.iloc[:80])
    pd.testing.assert_frame_equal(full.iloc[:80], truncated)


def test_positions_long_cheapest_and_short_most_expensive():
    signal = pd.DataFrame({"a": [0.5], "b": [0.1], "c": [-0.3], "d": [0.9]}, index=MONTHS[:1])
    w = positions(signal, n_long=1, n_short=1).iloc[0]
    assert w["d"] == 1.0 and w["c"] == -1.0
    assert w["a"] == 0.0 and w["b"] == 0.0
    assert w.sum() == pytest.approx(0.0)


def test_no_positions_when_too_few_signals():
    signal = pd.DataFrame({"a": [0.5], "b": [np.nan], "c": [np.nan]}, index=MONTHS[:1])
    assert (positions(signal, n_long=1, n_short=1) == 0).all().all()
