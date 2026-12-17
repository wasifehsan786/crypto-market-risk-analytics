"""Download raw data: Bitstamp BTC/USD minutes, Binance spot minutes, Bitstamp USDT/USD hours.

Everything lands in data/raw (not committed). Files that are already present and
verified are skipped, so a monthly refresh only fetches the new months.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from .config import ASSETS, BINANCE_BASE, BINANCE_FIRST_MONTH, BITSTAMP_API, BITSTAMP_REPO, RAW

UA = {"User-Agent": "crypto-market-risk-analytics"}


def _get(url: str, tries: int = 4) -> bytes | None:
    """GET with retries. Returns None for 404 (file not published)."""
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == tries - 1:
                raise
        time.sleep(2 ** attempt)
    return None


def bitstamp_btc() -> None:
    """Clone or update the public Bitstamp BTC/USD minute archive (Kaggle data, extended daily)."""
    target = RAW / "bitstamp_btcusd"
    if (target / ".git").exists():
        subprocess.run(["git", "-C", str(target), "pull", "-q", "--ff-only"], check=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", BITSTAMP_REPO, str(target)], check=True)


def _months(start: str, end: date) -> list[str]:
    out, d = [], datetime.strptime(start, "%Y-%m").date()
    while d < end.replace(day=1):
        out.append(d.strftime("%Y-%m"))
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def _fetch_zip(url: str, path) -> str:
    """Download one Binance zip and check it against its published SHA-256."""
    if path.exists():
        return "kept"
    data = _get(url)
    if data is None:
        return "missing"
    checksum = _get(url + ".CHECKSUM")
    if checksum is not None:
        expected = checksum.decode().split()[0]
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"checksum mismatch: {url}")
    path.write_bytes(data)
    return "new"


def binance(today: date | None = None) -> dict[str, dict[str, int]]:
    """Monthly 1-minute files for past months, daily files for the current month."""
    today = today or datetime.now(timezone.utc).date()
    months = _months(BINANCE_FIRST_MONTH, today)
    summary: dict[str, dict[str, int]] = {}

    def run(jobs):
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda j: _fetch_zip(j[1], j[2]), jobs))
        for (code, _, _), r in zip(jobs, results):
            summary.setdefault(code, {}).setdefault(r, 0)
            summary[code][r] += 1
        return results

    monthly = []
    for code, a in ASSETS.items():
        sym, folder = a["symbol"], RAW / "binance" / a["symbol"]
        folder.mkdir(parents=True, exist_ok=True)
        monthly += [(code, f"{BINANCE_BASE}/monthly/klines/{sym}/1m/{sym}-1m-{m}.zip", folder / f"{sym}-1m-{m}.zip")
                    for m in months]
    results = run(monthly)

    # Daily files: the current month, plus the last month while its monthly file is not out yet
    daily = []
    for code, a in ASSETS.items():
        sym, folder = a["symbol"], RAW / "binance" / a["symbol"]
        start = today.replace(day=1)
        last_month = months[-1]
        if (folder / f"{sym}-1m-{last_month}.zip").exists():
            for f in folder.glob(f"{sym}-1m-{last_month}-??.zip"):
                f.unlink()                                  # replaced by the monthly file
        else:
            start = datetime.strptime(last_month, "%Y-%m").date()
        d = start
        while d < today:
            daily.append((code, f"{BINANCE_BASE}/daily/klines/{sym}/1m/{sym}-1m-{d}.zip", folder / f"{sym}-1m-{d}.zip"))
            d += timedelta(days=1)
    run(daily)
    return summary


def usdt_usd(start: str = "2020-01-01") -> pd.DataFrame:
    """Hourly USDT/USD candles from Bitstamp, used for the peg check."""
    path = RAW / "bitstamp_usdtusd_1h.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["timestamp"])
    ts = int(old["timestamp"].max()) + 3600 if len(old) else int(pd.Timestamp(start, tz="UTC").timestamp())
    now = int(time.time())
    rows = []
    while ts < now:
        body = _get(f"{BITSTAMP_API}/usdtusd/?step=3600&limit=1000&start={ts}")
        candles = json.loads(body)["data"]["ohlc"] if body else []
        if not candles:
            ts += 1000 * 3600                               # before the pair was listed
            continue
        rows += candles
        ts = int(candles[-1]["timestamp"]) + 3600
    new = pd.DataFrame(rows)
    out = pd.concat([old, new]).astype({"timestamp": "int64"}).drop_duplicates("timestamp").sort_values("timestamp")
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    return out


def download_all() -> None:
    bitstamp_btc()
    print("binance:", binance())
    print("usdt/usd hours:", len(usdt_usd()))
