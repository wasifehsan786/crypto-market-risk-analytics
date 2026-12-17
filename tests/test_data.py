"""Checks on the published tables in data/marts."""
import numpy as np
import pandas as pd
import pytest

from cryptorisk.config import ASSETS, MARTS


@pytest.fixture(scope="module")
def fact():
    return pd.read_csv(MARTS / "fact_daily.csv.gz", parse_dates=["date"])


def test_six_series(fact):
    assert set(fact["series"]) == {"BTC_BS", *ASSETS}
    assert len(pd.read_csv(MARTS / "dim_series.csv")) == 6


def test_one_row_per_series_and_day(fact):
    assert not fact.duplicated(["series", "date"]).any()
    assert fact.groupby("series")["date"].apply(lambda s: s.is_monotonic_increasing).all()


def test_candles_follow_ohlc_rules(fact):
    assert (fact[["open", "high", "low", "close"]] > 0).all().all()
    assert (fact["high"] >= fact[["open", "close", "low"]].max(axis=1)).all()
    assert (fact["low"] <= fact[["open", "close"]].min(axis=1)).all()
    assert (fact["volume_usd"] >= 0).all()


def test_bitstamp_days_are_complete(fact):
    assert (fact.loc[fact["series"] == "BTC_BS", "minutes"] == 1440).all()


def test_returns_and_drawdowns_agree_with_prices(fact):
    for _, g in fact.groupby("series"):
        r = g["close"].pct_change()
        assert np.allclose(r.iloc[1:], g["return"].iloc[1:])
        assert np.allclose(g["drawdown"], g["close"] / g["close"].cummax() - 1)
    assert (fact["drawdown"] <= 0).all()


def test_data_is_recent(fact):
    newest = fact.groupby("series")["date"].max()
    assert (pd.Timestamp.now().normalize() - newest).dt.days.max() <= 40


def test_bitstamp_and_binance_bitcoin_agree():
    x = pd.read_csv(MARTS / "exchange_check.csv")
    assert x["gap_bp"].abs().median() < 50          # within 0.5% on a typical day


def test_halving_paths_start_at_100():
    p = pd.read_csv(MARTS / "halving_paths.csv")
    assert np.allclose(p.loc[p["days_since_halving"] == p.groupby("cycle")["days_since_halving"].transform("min"), "index_100"], 100)


def test_baskets_start_at_100_and_have_three_portfolios():
    b = pd.read_csv(MARTS / "basket_daily.csv")
    assert b["portfolio"].nunique() == 3
    first = b.groupby("portfolio").head(1)
    assert np.allclose(first["value"], 100 * (1 + first["return"]))


def test_correlations_are_valid():
    s = pd.read_csv(MARTS / "btc_sensitivity.csv")
    assert s["correlation"].between(-1, 1).all()
    m = pd.read_csv(MARTS / "correlation_matrix.csv")
    assert np.allclose(m.loc[m["asset"] == m["other"], "correlation"], 1)


def test_usdt_stays_near_one_dollar():
    p = MARTS / "usdt_peg_daily.csv"
    if p.exists():
        d = pd.read_csv(p)
        assert d["close"].between(0.9, 1.1).all()
