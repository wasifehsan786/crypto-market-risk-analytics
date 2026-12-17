"""Turn the raw downloads into one clean minute table per series (Parquet, not committed).

Rules carried over from the original Bitcoin project:
- raw files are never changed;
- timestamps become UTC datetimes;
- zero-volume and flat candles are kept (they mark minutes with no trades);
- no price is removed as an "outlier";
- every candle must obey Low <= Open, Close <= High and have positive prices.
"""
from __future__ import annotations

import io
import zipfile

import numpy as np
import pandas as pd

from .config import ASSETS, PROCESSED, RAW

COLS = ["open", "high", "low", "close", "volume"]
BINANCE_COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
                "quote_volume", "trades", "taker_base", "taker_quote", "ignore"]


def check_minutes(df: pd.DataFrame, name: str) -> dict:
    """Hard checks on a minute table; raises if any rule is broken."""
    problems = {
        "duplicate minutes": int(df["ts"].duplicated().sum()),
        "not sorted": int(not df["ts"].is_monotonic_increasing),
        "missing prices": int(df[COLS].isna().any(axis=1).sum()),
        "non-positive prices": int((df[["open", "high", "low", "close"]] <= 0).any(axis=1).sum()),
        "negative volume": int((df["volume"] < 0).sum()),
        "high below open/close/low": int((df["high"] < df[["open", "close", "low"]].max(axis=1)).sum()),
        "low above open/close": int((df["low"] > df[["open", "close"]].min(axis=1)).sum()),
        "not on a whole minute": int((df["ts"].dt.second != 0).sum()),
    }
    bad = {k: v for k, v in problems.items() if v}
    if bad:
        sample = df.loc[df["ts"].dt.second != 0].head(3).to_dict("records")
        raise ValueError(f"{name}: {bad} e.g. {sample}")
    return problems


def bitstamp_btc() -> pd.DataFrame:
    """Bitstamp BTC/USD: historical file plus daily updates, with known outages flagged."""
    src = RAW / "bitstamp_btcusd" / "data"
    parts = [pd.read_csv(src / "historical" / "btcusd_bitstamp_1min_2012-2025.csv.gz"),
             pd.read_csv(src / "updates" / "btcusd_bitstamp_1min_latest.csv")]
    df = pd.concat(parts, ignore_index=True).drop_duplicates("timestamp").sort_values("timestamp")
    df["ts"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)

    # Minutes inside a published outage or maintenance window
    prov = pd.read_csv(src / "provenance" / "btcusd_bitstamp_1min.csv")
    prov = prov[prov["flag"].isin(["confirmed_outage", "scheduled_maintenance", "suspected_outage"])]
    t = df["timestamp"].to_numpy()
    outage = np.zeros(len(df), dtype=bool)
    for s, e in zip(prov["start_timestamp"], prov["end_timestamp"]):
        outage[np.searchsorted(t, s):np.searchsorted(t, e)] = True
    df["outage"] = outage

    df = df[["ts", *COLS, "outage"]].reset_index(drop=True)
    check_minutes(df, "bitstamp BTC")
    return df


def _read_binance_zip(path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    if not raw.strip():
        return pd.DataFrame(columns=BINANCE_COLS)
    first = raw[:20].decode(errors="ignore")
    header = 0 if first[:1].isalpha() else None              # some newer files have a header row
    df = pd.read_csv(io.BytesIO(raw), header=header, names=BINANCE_COLS if header is None else None)
    if header == 0:
        df.columns = BINANCE_COLS
    return df


def binance(code: str) -> pd.DataFrame:
    sym = ASSETS[code]["symbol"]
    files = sorted((RAW / "binance" / sym).glob(f"{sym}-1m-*.zip"))
    if not files:
        raise FileNotFoundError(f"no Binance files for {sym}")
    df = pd.concat([_read_binance_zip(f) for f in files], ignore_index=True)
    t = pd.to_numeric(df["open_time"]).astype("int64").to_numpy()
    # Binance switched spot timestamps from milliseconds to microseconds in 2025
    t = np.where(t > 10**17, t // 10**6, np.where(t > 10**14, t // 1000, t))
    df["ts"] = pd.to_datetime(t, unit="ms", utc=True)
    # Some Binance candles (e.g. December 2017) are stamped seconds off the minute. Snap them to the
    # minute and, where that clashes with a real candle, keep the one that actually traded.
    off = df["ts"] != df["ts"].dt.floor("min")
    df["ts"] = df["ts"].dt.floor("min")
    df = df.sort_values(["ts", "trades"]).drop_duplicates("ts", keep="last")
    df = df[["ts", *COLS, "quote_volume", "trades"]].reset_index(drop=True)
    df.attrs["off_minute_rows"] = int(off.sum())
    check_minutes(df, f"binance {sym}")
    return df


def quality(df: pd.DataFrame, series: str, off_minute: int = 0) -> pd.DataFrame:
    """Per-year profile of a minute table: coverage, missing minutes, zero-volume and flat candles."""
    y = df["ts"].dt.year
    span = df.groupby(y)["ts"].agg(["min", "max"])
    expected = ((span["max"] - span["min"]).dt.total_seconds() // 60 + 1).astype(int)
    q = pd.DataFrame({
        "minutes": df.groupby(y).size(),
        "expected_minutes": expected,
        "zero_volume": (df["volume"] == 0).groupby(y).sum(),
        "flat_candles": (df["high"] == df["low"]).groupby(y).sum(),
        "outage_minutes": df["outage"].groupby(y).sum() if "outage" in df else 0,
    }).rename_axis("year").reset_index()
    q["missing_minutes"] = q["expected_minutes"] - q["minutes"]
    q["series"] = series
    q["off_minute_rows_fixed"] = 0
    q.loc[q.index[0], "off_minute_rows_fixed"] = off_minute          # reported once per series
    return q


def build_all() -> dict[str, int]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    (PROCESSED / "bars").mkdir(exist_ok=True)
    counts, qual = {}, []
    bs = bitstamp_btc()
    bs.to_parquet(PROCESSED / "BTC_bitstamp_1m.parquet", index=False)
    counts["BTC_bitstamp"] = len(bs)
    qual.append(quality(bs, "BTC_BS"))
    for code in ASSETS:
        df = binance(code)
        df.to_parquet(PROCESSED / f"{code}_binance_1m.parquet", index=False)
        counts[f"{code}_binance"] = len(df)
        counts[f"{code}_off_minute_rows"] = df.attrs["off_minute_rows"]
        qual.append(quality(df, code, df.attrs["off_minute_rows"]))
    pd.concat(qual, ignore_index=True).to_csv(PROCESSED / "bars" / "quality.csv", index=False)
    return counts
