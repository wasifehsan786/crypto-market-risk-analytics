"""Load minute candles and the published daily table into PostgreSQL + TimescaleDB, then run the SQL.

    python -m cryptorisk.load_db     (connection from PG* environment variables)
"""
from __future__ import annotations

import io
import time

import pandas as pd
import psycopg

from .config import ASSETS, HALVINGS, MARTS, PROCESSED, ROOT

SQL = ROOT / "sql"


def _copy(cur, table: str, cols: list[str], df: pd.DataFrame, chunk: int = 1_000_000) -> None:
    for i in range(0, len(df), chunk):
        buf = io.StringIO()
        df.iloc[i:i + chunk].to_csv(buf, index=False, header=False, na_rep="")
        buf.seek(0)
        with cur.copy(f"COPY {table} ({', '.join(cols)}) FROM STDIN (FORMAT csv, NULL '')") as cp:
            while data := buf.read(1 << 20):
                cp.write(data)


def statements(text: str) -> list[str]:
    """Split a SQL file on semicolons, keeping $$-quoted blocks (DO ... $$) whole."""
    out, buf, in_dollar = [], [], False
    for line in text.splitlines():
        if line.strip().startswith("--") and not in_dollar:
            continue
        buf.append(line)
        in_dollar ^= line.count("$$") % 2 == 1
        if not in_dollar and line.rstrip().endswith(";"):
            out.append("\n".join(buf).strip())
            buf = []
    if "".join(buf).strip():
        out.append("\n".join(buf).strip())
    return out


def run_sql(cur, name: str) -> None:
    """Run each statement on its own: TimescaleDB refreshes cannot run inside a transaction block."""
    t = time.time()
    for st in statements((SQL / name).read_text()):
        cur.execute(st)
    print(f"{name}: {time.time() - t:.0f}s")


def main() -> None:
    with psycopg.connect(autocommit=True) as con, con.cursor() as cur:
        for schema in ("market", "mart"):
            cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        run_sql(cur, "01_schema.sql")

        series = pd.read_csv(MARTS / "dim_series.csv")
        _copy(cur, "market.series", ["series", "asset", "name", "source", "quote", "role"],
              series[["series", "asset", "name", "source", "quote", "role"]])
        _copy(cur, "market.halving", ["cycle", "halving_date", "block_height", "reward_btc"],
              pd.DataFrame([(i + 1, *h) for i, h in enumerate(HALVINGS)]))

        files = {"BTC_BS": "BTC_bitstamp_1m.parquet", **{a: f"{a}_binance_1m.parquet" for a in ASSETS}}
        cols = ["series", "ts", "open", "high", "low", "close", "volume_usd"]
        for sid, f in files.items():
            t = time.time()
            m = pd.read_parquet(PROCESSED / f)
            m["volume_usd"] = m["quote_volume"] if "quote_volume" in m else m["volume"] * m["close"]
            m["series"] = sid
            m["ts"] = m["ts"].dt.strftime("%Y-%m-%d %H:%M:%S+00")
            _copy(cur, "market.candle_1m", cols, m[cols])
            print(f"loaded {sid}: {len(m):,} minutes in {time.time() - t:.0f}s")

        fact = pd.read_csv(MARTS / "fact_daily.csv.gz")
        fcols = ["series", "date", "open", "high", "low", "close", "volume_usd", "minutes", "return", "drawdown", "vol_30d", "vol_regime"]
        _copy(cur, "mart.fact_daily", fcols, fact[fcols])
        ep = pd.read_csv(MARTS / "drawdown_episodes.csv")
        ecols = ["series", "peak_date", "trough_date", "recovery_date", "depth"]
        _copy(cur, "mart.drawdown_episodes", ecols, ep[ecols])

        for name in ("02_aggregates.sql", "03_analysis.sql", "04_checks.sql"):
            run_sql(cur, name)

        cur.execute("""SELECT pg_size_pretty(before_compression_total_bytes), pg_size_pretty(after_compression_total_bytes),
                              round(before_compression_total_bytes::numeric / after_compression_total_bytes, 1)
                       FROM hypertable_compression_stats('market.candle_1m')""")
        print("minute table size before / after compression, ratio:", cur.fetchone())
        cur.execute("SELECT series, count(*), min(date), max(date) FROM market.v_daily GROUP BY 1 ORDER BY 1")
        for row in cur.fetchall():
            print(row)

if __name__ == "__main__":
    main()
