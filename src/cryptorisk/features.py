"""Daily features: returns, trend, volatility, all-time high, drawdown, regimes."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import DAYS_PER_YEAR, HALVINGS

REGIMES = ["Low", "Normal", "High", "Extreme"]


def add_features(d: pd.DataFrame) -> pd.DataFrame:
    d = d.sort_values("date").reset_index(drop=True).copy()
    c = d["close"]
    d["return"] = c.pct_change(fill_method=None)
    d["log_return"] = np.log(c / c.shift(1))
    for n in (7, 30, 90, 365):
        d[f"return_{n}d"] = c / c.shift(n) - 1
    for n in (50, 200):
        d[f"ma_{n}d"] = c.rolling(n, min_periods=n).mean()
    d["above_ma200"] = np.where(d["ma_200d"].isna(), np.nan, (c >= d["ma_200d"]).astype(float))
    for n in (30, 90):
        d[f"vol_{n}d"] = d["log_return"].rolling(n, min_periods=n).std() * np.sqrt(DAYS_PER_YEAR)
    d["ath"] = c.cummax()
    d["drawdown"] = c / d["ath"] - 1
    d["range_pct"] = (d["high"] - d["low"]) / d["open"]
    d["volume_ratio_30d"] = d["volume_usd"] / d["volume_usd"].rolling(30, min_periods=30).mean()

    # Volatility regime: where today's 30-day volatility sits in the coin's own history.
    # Thresholds are the full-sample 25th / 75th / 95th percentiles (descriptive, not a forecast).
    v = d["vol_30d"]
    q25, q75, q95 = v.quantile([0.25, 0.75, 0.95])
    d["vol_regime"] = pd.cut(v, [-np.inf, q25, q75, q95, np.inf], labels=REGIMES).astype("object")
    d["trend_regime"] = np.select([d["above_ma200"] == 1, d["above_ma200"] == 0], ["Above 200-day", "Below 200-day"], None)

    # Days since the latest Bitcoin halving
    hd = pd.to_datetime([h[0] for h in HALVINGS], utc=True)
    idx = np.searchsorted(hd.values, d["date"].values, side="right") - 1
    d["halving_cycle"] = np.where(idx >= 0, idx + 1, 0)
    d["days_since_halving"] = np.where(idx >= 0, (d["date"].values - hd.values[np.clip(idx, 0, None)]).astype("timedelta64[D]").astype(int), np.nan)
    return d


def regime_thresholds(d: pd.DataFrame) -> dict:
    q = d["vol_30d"].quantile([0.25, 0.75, 0.95])
    return {"p25": q.iloc[0], "p75": q.iloc[1], "p95": q.iloc[2]}


def drawdown_episodes(d: pd.DataFrame, min_depth: float = -0.20) -> pd.DataFrame:
    """Each fall from an all-time high to the next new high (or to today if not recovered)."""
    rows, peak_i, in_dd = [], 0, False
    c = d["close"].to_numpy()
    dates = d["date"].to_numpy()
    ath = d["ath"].to_numpy()
    start = 0
    for i in range(1, len(d)):
        if c[i] < ath[i] and not in_dd:
            in_dd, start = True, i - 1
        elif c[i] >= ath[i] and in_dd:
            rows.append((start, i))
            in_dd = False
    if in_dd:
        rows.append((start, None))
    out = []
    for s, e in rows:
        seg = c[s:(e if e is not None else len(c))]
        t = s + int(np.argmin(seg))
        depth = c[t] / c[s] - 1
        if depth > min_depth:
            continue
        out.append({
            "peak_date": dates[s], "peak_close": c[s], "trough_date": dates[t], "trough_close": c[t],
            "depth": depth, "recovery_date": dates[e] if e is not None else pd.NaT,
            "days_to_trough": int((dates[t] - dates[s]) / np.timedelta64(1, "D")),
            "days_to_recover": int((dates[e] - dates[t]) / np.timedelta64(1, "D")) if e is not None else None,
            "recovered": e is not None,
        })
    ep = pd.DataFrame(out)
    if len(ep):
        ep["total_days"] = ep["days_to_trough"] + ep["days_to_recover"].fillna(
            (d["date"].iloc[-1] - ep["trough_date"]).dt.days)
        ep = ep.sort_values("depth").reset_index(drop=True)
        ep["rank"] = np.arange(1, len(ep) + 1)
    return ep


def regime_spells(d: pd.DataFrame) -> pd.DataFrame:
    """Consecutive runs of the same volatility regime."""
    r = d[["date", "vol_regime"]].dropna()
    grp = (r["vol_regime"] != r["vol_regime"].shift()).cumsum()
    s = r.groupby(grp).agg(regime=("vol_regime", "first"), start=("date", "first"), end=("date", "last"), days=("date", "size"))
    return s.reset_index(drop=True)
