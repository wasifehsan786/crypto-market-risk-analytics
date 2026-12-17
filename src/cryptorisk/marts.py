"""Build the committed tables in data/marts from the clean minute data."""
from __future__ import annotations

import gzip

import numpy as np
import pandas as pd

from . import analysis, bars, features
from .config import ASSETS, HALVINGS, MARTS, PROCESSED, RAW


def _write(df: pd.DataFrame, name: str, gz: bool = False) -> None:
    MARTS.mkdir(parents=True, exist_ok=True)
    df = df.copy()
    for c in df.columns:
        if isinstance(df[c].dtype, pd.DatetimeTZDtype):
            v = df[c].dropna()
            df[c] = df[c].dt.strftime("%Y-%m-%d" if (v.dt.floor("D") == v).all() else "%Y-%m-%d %H:%M")
    text = df.to_csv(index=False, float_format="%.10g", lineterminator="\n")
    if gz:
        with gzip.GzipFile(MARTS / f"{name}.csv.gz", "wb", mtime=0) as f:   # mtime=0 keeps rebuilds identical
            f.write(text.encode())
    else:
        (MARTS / f"{name}.csv").write_text(text)


def build_bars() -> None:
    """Minute Parquet -> daily (with realized volatility) and hourly candles per series."""
    out = PROCESSED / "bars"
    out.mkdir(parents=True, exist_ok=True)
    files = {"BTC_BS": PROCESSED / "BTC_bitstamp_1m.parquet", **{a: PROCESSED / f"{a}_binance_1m.parquet" for a in ASSETS}}
    for sid, path in files.items():
        m = pd.read_parquet(path)
        bars.daily(m).to_parquet(out / f"{sid}_daily.parquet", index=False)
        bars.hourly(m).to_parquet(out / f"{sid}_hourly.parquet", index=False)


def load_series() -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Daily and hourly candles per series. Series ids: BTC, ETH, BNB, XRP, SOL (Binance) and BTC_BS (Bitstamp)."""
    daily, hourly = {}, {}
    for sid in ["BTC_BS", *ASSETS]:
        daily[sid] = features.add_features(pd.read_parquet(PROCESSED / "bars" / f"{sid}_daily.parquet"))
        h = pd.read_parquet(PROCESSED / "bars" / f"{sid}_hourly.parquet")
        h["log_return"] = np.log(h["close"] / h["close"].shift(1))
        h.loc[h["hour"].diff() != pd.Timedelta(hours=1), "log_return"] = np.nan   # no return across gaps
        hourly[sid] = h
    return daily, hourly


def build() -> dict:
    daily, hourly = load_series()

    # ---- dimensions ----
    dim_series = pd.DataFrame([
        {"series": "BTC_BS", "asset": "BTC", "name": "Bitcoin", "source": "Bitstamp", "quote": "USD",
         "role": ASSETS["BTC"]["role"], "color": ASSETS["BTC"]["color"]},
        *[{"series": a, "asset": a, "name": v["name"], "source": "Binance", "quote": "USDT", "role": v["role"], "color": v["color"]}
          for a, v in ASSETS.items()]])
    dim_series["first_date"] = dim_series["series"].map(lambda s: daily[s]["date"].min())
    dim_series["last_date"] = dim_series["series"].map(lambda s: daily[s]["date"].max())
    dim_series["sort"] = range(len(dim_series))
    _write(dim_series, "dim_series")
    _write(pd.DataFrame(HALVINGS, columns=["halving_date", "block_height", "reward_btc"]).assign(
        halving_date=lambda d: pd.to_datetime(d["halving_date"], utc=True), cycle=range(1, len(HALVINGS) + 1)), "dim_halving")

    # ---- daily fact (all series) ----
    binance_daily = pd.concat([daily[a].assign(asset=a) for a in ASSETS], ignore_index=True)
    rel = analysis.rolling_vs_btc(binance_daily)
    fact = pd.concat([d.assign(series=s) for s, d in daily.items()], ignore_index=True)
    fact["asset"] = fact["series"].str.replace("_BS", "", regex=False)
    fact = fact.merge(rel.rename(columns={"asset": "series"}), on=["series", "date"], how="left")
    keep = ["series", "asset", "date", "open", "high", "low", "close", "volume_usd", "minutes", "coverage", "low_coverage",
            "return", "log_return", "return_7d", "return_30d", "return_90d", "return_365d", "ma_50d", "ma_200d", "above_ma200",
            "vol_30d", "vol_90d", "realized_vol", "ath", "drawdown", "range_pct", "volume_ratio_30d", "vol_regime",
            "trend_regime", "halving_cycle", "days_since_halving", "corr_btc_90d", "beta_btc_90d", "outage_minutes"]
    # Daily return in 1-point buckets for the histogram (-20 = -20% or worse, 20 = +20% or more)
    fact["return_bin"] = np.clip(np.floor(fact["return"] * 100), -20, 20)
    keep.append("return_bin")
    _write(fact[keep], "fact_daily", gz=True)

    # Month-end to month-end and year-end to year-end returns
    mrows, yrows = [], []
    for s, d in daily.items():
        c = d.set_index("date")["close"]
        m = c.groupby(c.index.to_period("M") if c.index.tz is None else c.index.tz_localize(None).to_period("M")).last()
        mret = m.pct_change().dropna()
        mrows.append(pd.DataFrame({"series": s, "month_start": mret.index.to_timestamp(), "year": mret.index.year,
                                   "month": mret.index.month, "month_return": mret.values}))
        y = c.groupby(c.index.year).last()
        first = c.iloc[0]
        yret = y.pct_change()
        yret.iloc[0] = y.iloc[0] / first - 1
        yrows.append(pd.DataFrame({"series": s, "year": y.index, "year_return": yret.values,
                                   "full_year": [(yy > c.index[0].year) and (yy < pd.Timestamp.now().year) for yy in y.index]}))
    _write(pd.concat(mrows, ignore_index=True), "monthly_returns")
    _write(pd.concat(yrows, ignore_index=True), "yearly_returns")

    # ---- drawdowns, regimes ----
    eps, spells, reg = [], [], []
    for s, d in daily.items():
        eps.append(features.drawdown_episodes(d).assign(series=s))
        sp = features.regime_spells(d).assign(series=s)
        spells.append(sp)
        t = features.regime_thresholds(d)
        g = d.dropna(subset=["vol_regime"]).groupby("vol_regime")
        r = g.agg(days=("date", "size"), mean_return=("return", "mean"), median_return=("return", "median"),
                  positive_days=("return", lambda x: (x > 0).mean()), daily_vol=("return", "std"),
                  avg_vol_30d=("vol_30d", "mean"), worst_day=("return", "min")).reset_index()
        r["avg_spell_days"] = r["vol_regime"].map(sp.groupby("regime")["days"].mean())
        r["series"] = s
        r = r.assign(**{f"threshold_{k}": v for k, v in t.items()})
        reg.append(r)
    _write(pd.concat(eps, ignore_index=True), "drawdown_episodes")
    _write(pd.concat(spells, ignore_index=True), "regime_spells")
    _write(pd.concat(reg, ignore_index=True), "regime_summary")

    # ---- cross-asset (Binance, common period) ----
    common_start = binance_daily.groupby("asset")["date"].min().max()
    sens_all = analysis.btc_sensitivity(binance_daily).assign(period="Each coin's full history")
    sens_common = analysis.btc_sensitivity(binance_daily, common_start).assign(period="Common period")
    _write(pd.concat([sens_all, sens_common], ignore_index=True), "btc_sensitivity")
    _write(analysis.correlation_matrix(binance_daily, common_start), "correlation_matrix")
    btc_c = binance_daily[(binance_daily["asset"] == "BTC") & (binance_daily["date"] >= common_start) & (binance_daily["return"] <= analysis.CRASH_DAY)]
    crash = pd.concat([pd.DataFrame([{"series": "BTC", "avg_on_crash_days": btc_c["return"].mean(), "fell_more_than_btc": np.nan,
                                      "corr_calm_days": 1.0, "corr_big_move_days": 1.0, "beta": 1.0, "down_beta": 1.0, "up_beta": 1.0,
                                      "crash_days": len(btc_c)}]),
                       sens_common.rename(columns={"asset": "series", "fell_more_than_btc_on_crash_days": "fell_more_than_btc"})[
                           ["series", "avg_on_crash_days", "fell_more_than_btc", "corr_calm_days", "corr_big_move_days", "beta", "down_beta", "up_beta", "crash_days"]]],
                      ignore_index=True)
    _write(crash, "crash_days")
    hb = pd.concat([hourly[a].assign(asset=a) for a in ASSETS], ignore_index=True)
    _write(analysis.lead_lag(hb), "lead_lag")
    prof = analysis.hourly_profile(pd.concat([hb, hourly["BTC_BS"].assign(asset="BTC_BS")], ignore_index=True))
    _write(prof.rename(columns={"asset": "series"}), "hourly_profile")

    eth_btc = daily["ETH"][["date", "close"]].merge(daily["BTC"][["date", "close"]], on="date", suffixes=("_eth", "_btc"))
    eth_btc["eth_btc"] = eth_btc["close_eth"] / eth_btc["close_btc"]
    _write(eth_btc[["date", "eth_btc"]], "eth_btc")

    paths, cycles = analysis.halving_paths(daily["BTC_BS"])
    _write(paths, "halving_paths")
    _write(cycles, "halving_cycles")

    bvals, bsum, bstart = analysis.baskets(binance_daily)
    _write(bvals, "basket_daily")
    _write(bsum, "basket_summary")

    asset_perf = pd.DataFrame([{"series": s, **analysis.perf(d.loc[d["date"] >= common_start, "return"])}
                               for s, d in daily.items() if s != "BTC_BS"])
    _write(asset_perf, "asset_performance_common")

    peg = None
    usdt_path = RAW / "bitstamp_usdtusd_1h.csv"
    if usdt_path.exists():
        peg, events = analysis.usdt_peg(pd.read_csv(usdt_path))
        _write(peg, "usdt_peg_daily")
        _write(events, "usdt_peg_events")
    q = PROCESSED / "bars" / "quality.csv"
    if q.exists():
        _write(pd.read_csv(q), "data_quality")
    xc = analysis.exchange_check(daily["BTC_BS"], daily["BTC"])
    _write(xc, "exchange_check")

    return {"daily": daily, "hourly": hourly, "fact": fact, "common_start": common_start, "basket_start": bstart,
            "sensitivity": sens_common, "basket": bsum, "cycles": cycles, "peg": peg, "exchange": xc, "asset_perf": asset_perf}
