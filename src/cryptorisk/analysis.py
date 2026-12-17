"""Cross-asset, cycle, intraday, basket and peg analysis.

All cross-asset work uses the Binance USDT series so every coin comes from the same
exchange and the same quote currency.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ASSETS, DAYS_PER_YEAR, HALVINGS, SESSIONS

CRASH_DAY = -0.05          # a Bitcoin "crash day": daily return of -5% or worse


# ---------- helpers ----------
def wide(daily: pd.DataFrame, col: str = "log_return") -> pd.DataFrame:
    return daily.pivot(index="date", columns="asset", values=col).sort_index()


def max_drawdown(values: pd.Series) -> float:
    return float((values / values.cummax() - 1).min())


def perf(r: pd.Series) -> dict:
    """Summary of a simple daily-return series."""
    r = r.dropna()
    value = (1 + r).cumprod()
    years = len(r) / DAYS_PER_YEAR
    return {
        "days": len(r),
        "total_return": value.iloc[-1] - 1,
        "cagr": value.iloc[-1] ** (1 / years) - 1,
        "volatility": r.std() * np.sqrt(DAYS_PER_YEAR),
        "max_drawdown": max_drawdown(value),
        "worst_day": r.min(),
        "best_day": r.max(),
        "var_95": r.quantile(0.05),
        "cvar_95": r[r <= r.quantile(0.05)].mean(),
        "positive_days": (r > 0).mean(),
    }


# ---------- relationship with Bitcoin ----------
def rolling_vs_btc(daily: pd.DataFrame, window: int = 90) -> pd.DataFrame:
    lr = wide(daily)
    out = []
    for a in lr.columns.drop("BTC"):
        pair = lr[["BTC", a]].dropna()
        corr = pair["BTC"].rolling(window, min_periods=window).corr(pair[a])
        cov = pair["BTC"].rolling(window, min_periods=window).cov(pair[a])
        beta = cov / pair["BTC"].rolling(window, min_periods=window).var()
        out.append(pd.DataFrame({"date": pair.index, "asset": a, "corr_btc_90d": corr.values, "beta_btc_90d": beta.values}))
    return pd.concat(out, ignore_index=True)


def _beta(x: pd.Series, y: pd.Series) -> float:
    return float(np.cov(x, y)[0, 1] / np.var(x, ddof=1)) if len(x) > 2 else np.nan


def btc_sensitivity(daily: pd.DataFrame, start=None) -> pd.DataFrame:
    """Correlation and beta to Bitcoin overall, on up days, down days and crash days."""
    r = wide(daily, "return")
    if start is not None:
        r = r[r.index >= start]
    rows = []
    for a in r.columns.drop("BTC"):
        p = r[["BTC", a]].dropna()
        up, down, crash = p[p["BTC"] > 0], p[p["BTC"] < 0], p[p["BTC"] <= CRASH_DAY]
        rows.append({
            "asset": a, "days": len(p), "correlation": p["BTC"].corr(p[a]),
            "beta": _beta(p["BTC"], p[a]), "up_beta": _beta(up["BTC"], up[a]), "down_beta": _beta(down["BTC"], down[a]),
            "crash_days": len(crash), "avg_btc_on_crash_days": crash["BTC"].mean(), "avg_on_crash_days": crash[a].mean(),
            "fell_more_than_btc_on_crash_days": (crash[a] < crash["BTC"]).mean(),
            "corr_calm_days": p.loc[p["BTC"].abs() < 0.02, "BTC"].corr(p.loc[p["BTC"].abs() < 0.02, a]),
            "corr_big_move_days": p.loc[p["BTC"].abs() >= 0.05, "BTC"].corr(p.loc[p["BTC"].abs() >= 0.05, a]),
        })
    return pd.DataFrame(rows)


def correlation_matrix(daily: pd.DataFrame, start=None) -> pd.DataFrame:
    r = wide(daily)
    if start is not None:
        r = r[r.index >= start]
    m = r.dropna().corr()
    return m.stack().rename("correlation").rename_axis(["asset", "other"]).reset_index()


def lead_lag(hourly: pd.DataFrame, lags=range(-3, 4)) -> pd.DataFrame:
    """Correlation of each coin's hourly return with Bitcoin's return k hours earlier.
    A higher value at k = +1 than at k = -1 means Bitcoin tends to move first."""
    lr = hourly.pivot(index="hour", columns="asset", values="log_return")
    rows = []
    for a in lr.columns.drop("BTC"):
        p = lr[["BTC", a]].dropna()
        for year, g in p.groupby(p.index.year):
            for k in lags:
                rows.append({"asset": a, "year": year, "lag_hours": k, "correlation": g[a].corr(g["BTC"].shift(k))})
    return pd.DataFrame(rows)


# ---------- cycles ----------
def halving_paths(btc: pd.DataFrame, horizon: int = 1460, peak_window: int = 730) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bitcoin price indexed to 100 on each halving day, and a summary per cycle.

    A cycle runs from one halving to the next. Its peak is the highest close in the first
    two years after the halving; the trough is the lowest close after that peak and before
    the next halving (or today, for the cycle still running)."""
    paths, summary = [], []
    s = btc.set_index("date")["close"]
    days = [pd.Timestamp(h[0], tz="UTC") for h in HALVINGS]
    for n, (day, height, reward) in enumerate(HALVINGS, start=1):
        h = days[n - 1]
        end = days[n] if n < len(days) else h + pd.Timedelta(days=horizon)
        seg = s[(s.index >= h) & (s.index < end)]
        if seg.empty:
            continue
        base = seg.iloc[0]
        paths.append(pd.DataFrame({"cycle": n, "halving_date": h, "date": seg.index,
                                   "days_since_halving": (seg.index - h).days, "index_100": seg.values / base * 100}))
        early = seg[seg.index < h + pd.Timedelta(days=peak_window)]
        peak_day = early.idxmax()
        after = seg[seg.index >= peak_day]
        trough_day = after.idxmin()
        before = s[(s.index < h) & (s.index >= h - pd.Timedelta(days=365))]
        summary.append({
            "cycle": n, "halving_date": h, "block_height": height, "reward_btc": reward,
            "price_at_halving": base, "return_year_before": base / before.iloc[0] - 1 if len(before) else np.nan,
            "peak_date": peak_day, "peak_price": early.max(), "days_to_peak": (peak_day - h).days,
            "peak_multiple": early.max() / base, "trough_after_peak_date": trough_day, "trough_price": after.min(),
            "fall_from_peak": after.min() / early.max() - 1, "days_peak_to_trough": (trough_day - peak_day).days,
            "cycle_days": len(seg), "complete": n < len(days),
            "return_1y": seg.iloc[min(364, len(seg) - 1)] / base - 1 if len(seg) > 364 else np.nan,
            "return_whole_cycle": seg.iloc[-1] / base - 1,
        })
    return pd.concat(paths, ignore_index=True), pd.DataFrame(summary)


# ---------- intraday ----------
def session_of(hour: int) -> str:
    return next(name for name, hours in SESSIONS.items() if hour in hours)


def hourly_profile(hourly: pd.DataFrame) -> pd.DataFrame:
    h = hourly.copy()
    h["year"] = h["hour"].dt.year
    h["hour_utc"] = h["hour"].dt.hour
    h["weekday"] = h["hour"].dt.dayofweek
    h["abs_return"] = h["log_return"].abs()
    day_vol = h.groupby([h["asset"], h["hour"].dt.floor("D")])["volume_usd"].transform("sum")
    h["volume_share"] = h["volume_usd"] / day_vol
    g = h.groupby(["asset", "year", "weekday", "hour_utc"])
    p = g.agg(hours=("abs_return", "size"), mean_abs_return=("abs_return", "mean"), mean_return=("log_return", "mean"),
              volume_share=("volume_share", "mean"), volume_usd=("volume_usd", "sum")).reset_index()
    p["session"] = p["hour_utc"].map(session_of)
    p["is_weekend"] = p["weekday"] >= 5
    return p


# ---------- equal-weight basket vs Bitcoin ----------
def baskets(daily: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Bitcoin only, 50/50 Bitcoin-Ethereum, and all five coins equally weighted,
    rebalanced at the start of each month, from the first day all five have prices."""
    r = wide(daily, "return")
    start = r.dropna().index.min()
    r = r[r.index >= start].dropna()
    portfolios = {"Bitcoin only": {"BTC": 1.0}, "Bitcoin + Ethereum": {"BTC": 0.5, "ETH": 0.5},
                  "Equal-weight 5 coins": {a: 1 / len(ASSETS) for a in ASSETS}}
    out, rows = [], []
    month = r.index.tz_localize(None).to_period("M")
    for name, w in portfolios.items():
        cols = list(w)
        weights = pd.Series(w)
        values = []
        hold = weights.copy()
        prev_month = None
        for day, m in zip(r.index, month):
            if m != prev_month:                       # rebalance to target weights
                hold = weights / weights.sum()
                prev_month = m
            day_r = float((hold * r.loc[day, cols]).sum())
            hold = hold * (1 + r.loc[day, cols])
            hold = hold / hold.sum()
            values.append(day_r)
        ret = pd.Series(values, index=r.index)
        val = (1 + ret).cumprod() * 100
        out.append(pd.DataFrame({"portfolio": name, "date": r.index, "return": ret.values, "value": val.values,
                                 "drawdown": (val / val.cummax() - 1).values}))
        crash = ret[r["BTC"] <= CRASH_DAY]
        rows.append({"portfolio": name, **perf(ret), "avg_on_btc_crash_days": crash.mean(), "btc_crash_days": len(crash)})
    return pd.concat(out, ignore_index=True), pd.DataFrame(rows), start


# ---------- USDT peg and exchange agreement ----------
def usdt_peg(usdt_hours: pd.DataFrame, band: float = 0.10) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily USDT/USD peg statistics from hourly closes.

    Single-trade highs and lows are not used: the feed has a few broken prints (for example
    a "high" of $2,960). Hours whose close is more than 10% from $1 are treated as bad prints
    and counted, not used."""
    u = usdt_hours.copy()
    u["hour"] = pd.to_datetime(u["timestamp"].astype("int64"), unit="s", utc=True)
    for c in ["open", "high", "low", "close", "volume"]:
        u[c] = u[c].astype(float)
    u["bad_print"] = (u["close"] - 1).abs() > band
    u = u[u["hour"] < pd.Timestamp.now(tz="UTC").floor("D")]          # complete days only
    good = u[~u["bad_print"]]
    d = good.groupby(good["hour"].dt.floor("D")).agg(
        close=("close", "last"), lowest_hourly_close=("close", "min"), highest_hourly_close=("close", "max"),
        volume_usdt=("volume", "sum"), hours=("hour", "size"))
    d["bad_prints"] = u.groupby(u["hour"].dt.floor("D"))["bad_print"].sum().reindex(d.index).fillna(0).astype(int)
    d = d.rename_axis("date").reset_index()
    d["deviation_bp"] = (d["close"] - 1) * 10_000
    d["low_bp"] = (d["lowest_hourly_close"] - 1) * 10_000
    d["high_bp"] = (d["highest_hourly_close"] - 1) * 10_000
    d["max_abs_bp"] = d[["low_bp", "high_bp"]].abs().max(axis=1)
    # Episodes: consecutive days with an hourly close more than 50 bp (0.5%) away from $1
    flag = d["max_abs_bp"] > 50
    grp = (flag != flag.shift()).cumsum().rename("episode")
    ev = (d[flag].groupby(grp[flag])
          .agg(start=("date", "first"), end=("date", "last"), days=("date", "size"),
               lowest_price=("lowest_hourly_close", "min"), highest_price=("highest_hourly_close", "max"),
               max_abs_bp=("max_abs_bp", "max"))
          .sort_values("max_abs_bp", ascending=False).reset_index(drop=True))
    ev["direction"] = np.where(1 - ev["lowest_price"] > ev["highest_price"] - 1, "Below $1", "Above $1")
    return d, ev


def exchange_check(bitstamp_btc: pd.DataFrame, binance_btc: pd.DataFrame) -> pd.DataFrame:
    """Bitstamp BTC/USD vs Binance BTC/USDT daily close: the gap reflects USDT's price and exchange differences."""
    a = bitstamp_btc[["date", "close"]].rename(columns={"close": "bitstamp_usd"})
    b = binance_btc[["date", "close"]].rename(columns={"close": "binance_usdt"})
    m = a.merge(b, on="date")
    m["gap_bp"] = (m["binance_usdt"] / m["bitstamp_usd"] - 1) * 10_000
    return m
