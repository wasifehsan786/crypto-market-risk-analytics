"""Tests for the methods, on small hand-made data."""
import numpy as np
import pandas as pd
import pytest

from cryptorisk import analysis, bars, clean, features


def minutes(start, n, price=100.0, step=0.0, vol=1.0):
    ts = pd.date_range(start, periods=n, freq="1min", tz="UTC")
    close = price + step * np.arange(n)
    return pd.DataFrame({"ts": ts, "open": close, "high": close + 1, "low": close - 1, "close": close, "volume": vol})


def test_daily_candles_use_first_last_max_min_and_drop_partial_days():
    m = minutes("2024-01-01 00:01", 3 * 1440 - 1, step=0.01)   # first day starts one minute late
    d = bars.daily(m, today=pd.Timestamp("2024-01-05", tz="UTC"))
    assert list(d["date"].dt.day) == [2, 3]                      # partial 1 January dropped
    day = m[m["ts"].dt.day == 2]
    row = d.iloc[0]
    assert row["open"] == day["open"].iloc[0] and row["close"] == day["close"].iloc[-1]
    assert row["high"] == day["high"].max() and row["low"] == day["low"].min()
    assert row["minutes"] == 1440
    assert row["volume_usd"] == pytest.approx((day["volume"] * day["close"]).sum())


def test_today_is_never_a_complete_day():
    m = minutes("2024-01-01", 2 * 1440)
    d = bars.daily(m, today=pd.Timestamp("2024-01-02", tz="UTC"))
    assert d["date"].max() == pd.Timestamp("2024-01-01", tz="UTC")


def test_bad_candle_is_rejected():
    m = minutes("2024-01-01", 10)
    m.loc[3, "high"] = m.loc[3, "close"] - 5
    with pytest.raises(ValueError):
        clean.check_minutes(m, "test")


def test_drawdown_episode_depth_and_recovery():
    close = [100, 120, 90, 60, 80, 125, 130]
    d = pd.DataFrame({"date": pd.date_range("2024-01-01", periods=7, tz="UTC"), "close": close})
    d["ath"] = d["close"].cummax()
    ep = features.drawdown_episodes(d)
    assert len(ep) == 1
    e = ep.iloc[0]
    assert e["peak_close"] == 120 and e["trough_close"] == 60
    assert e["depth"] == pytest.approx(-0.5)
    assert e["days_to_trough"] == 2 and e["days_to_recover"] == 2


def test_volatility_regimes_follow_percentiles():
    n = 400
    d = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=n, tz="UTC"), "open": 1.0, "high": 1.0, "low": 1.0,
                      "close": np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.02, n))), "volume_usd": 1.0})
    f = features.add_features(d)
    v = f["vol_30d"]
    assert (f.loc[v <= v.quantile(0.25), "vol_regime"] == "Low").all()
    assert (f.loc[v > v.quantile(0.95), "vol_regime"] == "Extreme").all()
    assert f["vol_regime"].isna().sum() == v.isna().sum()


def test_rebalanced_basket_matches_hand_calculation():
    dates = pd.date_range("2024-01-30", periods=4, tz="UTC")        # crosses a month end
    rows = []
    rets = {"BTC": [0.0, 0.10, 0.10, 0.0], "ETH": [0.0, -0.10, 0.20, 0.0]}
    for a in ["BTC", "ETH", "BNB", "XRP", "SOL"]:
        for d, r in zip(dates, rets.get(a, [0.0] * 4)):
            rows.append({"asset": a, "date": d, "return": r, "log_return": np.log1p(r)})
    _, summary, _ = analysis.baskets(pd.DataFrame(rows))
    two = summary.set_index("portfolio").loc["Bitcoin + Ethereum", "total_return"]
    # day 2: 0.5*10% + 0.5*-10% = 0; day 3 (new month, back to 50/50): 0.5*10% + 0.5*20% = 15%
    assert two == pytest.approx(0.15)


def test_lead_lag_finds_a_one_hour_follow():
    rng = np.random.default_rng(1)
    hours = pd.date_range("2024-01-01", periods=3000, freq="h", tz="UTC")
    btc = rng.normal(0, 0.01, len(hours))
    alt = np.r_[0, btc[:-1]] + rng.normal(0, 0.002, len(hours))     # follows Bitcoin by one hour
    h = pd.concat([pd.DataFrame({"hour": hours, "asset": "BTC", "log_return": btc}),
                   pd.DataFrame({"hour": hours, "asset": "ETH", "log_return": alt})])
    ll = analysis.lead_lag(h)
    best = ll.groupby("lag_hours")["correlation"].mean().idxmax()
    assert best == 1


def test_usdt_peg_flags_moves_beyond_half_a_percent():
    ts = pd.date_range("2024-01-01", periods=72, freq="h", tz="UTC")
    price = np.full(72, 1.0)
    price[30] = 0.990
    price[50] = 9.0                                                  # a broken print, ignored
    u = pd.DataFrame({"timestamp": ts.astype("int64") // 10**9, "open": price, "high": price, "low": price,
                      "close": price, "volume": 1.0})
    daily, events = analysis.usdt_peg(u)
    assert len(events) == 1 and events.iloc[0]["max_abs_bp"] == pytest.approx(100)
    assert daily["bad_prints"].sum() == 1
