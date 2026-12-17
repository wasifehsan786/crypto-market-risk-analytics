"""Minute candles -> hourly and daily candles, plus realized volatility.

OHLC is aggregated the financial way (first open, max high, min low, last close,
summed volume), never by averaging prices. Partial days at the start and end of a
series are dropped so no return is computed from an incomplete day.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import COMPLETE_DAY_SHARE, DAYS_PER_YEAR

AGG = {"open": "first", "high": "max", "low": "min", "close": "last", "volume_usd": "sum", "minutes": "size"}


def _with_usd_volume(m: pd.DataFrame) -> pd.DataFrame:
    m = m.copy()
    # Binance reports volume in USDT; Bitstamp in BTC, so value it at the minute's close
    m["volume_usd"] = m["quote_volume"] if "quote_volume" in m else m["volume"] * m["close"]
    m["minutes"] = 1
    return m


def hourly(m: pd.DataFrame) -> pd.DataFrame:
    m = _with_usd_volume(m)
    h = m.groupby(m["ts"].dt.floor("h")).agg(AGG).rename_axis("hour").reset_index()
    return h[h["minutes"] >= 0.95 * 60].reset_index(drop=True)


def daily(m: pd.DataFrame, today: pd.Timestamp | None = None) -> pd.DataFrame:
    m = _with_usd_volume(m)
    day = m["ts"].dt.floor("D")
    d = m.groupby(day).agg(AGG).rename_axis("date").reset_index()

    # Realized volatility from 5-minute log returns (1-minute returns are too noisy)
    c5 = m.set_index("ts")["close"].resample("5min").last().dropna()
    r5 = np.log(c5).diff().dropna()
    rv = (r5 ** 2).groupby(r5.index.floor("D")).sum()
    d["realized_vol"] = d["date"].map(np.sqrt(rv * DAYS_PER_YEAR))

    if "outage" in m:
        d["outage_minutes"] = m.groupby(day)["outage"].sum().to_numpy()
    d["coverage"] = d["minutes"] / 1440
    d["low_coverage"] = d["coverage"] < COMPLETE_DAY_SHARE

    # Drop partial days at either end (first/last day, or today in UTC)
    today = today or pd.Timestamp.now(tz="UTC").floor("D")
    first_full = d.index[0] + (1 if d["coverage"].iloc[0] < 1 else 0)
    d = d.iloc[first_full:]
    d = d[d["date"] < today]
    if len(d) and d["coverage"].iloc[-1] < COMPLETE_DAY_SHARE:
        d = d.iloc[:-1]
    return d.reset_index(drop=True)
