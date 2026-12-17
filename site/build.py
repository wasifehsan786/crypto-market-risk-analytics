"""Build the public findings page (GitHub Pages) from data/marts.

    python site/build.py   ->   site/_build/index.html
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cryptorisk.config import ASSETS, MARTS  # noqa: E402

OUT = ROOT / "site" / "_build"
TEMPLATE = ROOT / "site" / "template.html"
COLORS = {a: v["color"] for a, v in ASSETS.items()}
NAMES = {a: v["name"] for a, v in ASSETS.items()}


def r(x, d=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), d)


def series(df, x, y, d=4):
    df = df.dropna(subset=[y])
    return {"x": df[x].astype(str).str[:10].tolist(), "y": [r(v, d) for v in df[y]]}


def main() -> None:
    fact = pd.read_csv(MARTS / "fact_daily.csv.gz", parse_dates=["date"])
    key = (ROOT / "docs" / "key_numbers.md").read_text()
    bs = fact[fact["series"] == "BTC_BS"]
    last = bs.iloc[-1]
    halv = pd.read_csv(MARTS / "dim_halving.csv")
    cycles = pd.read_csv(MARTS / "halving_cycles.csv")
    paths = pd.read_csv(MARTS / "halving_paths.csv")
    sens = pd.read_csv(MARTS / "btc_sensitivity.csv").query("period == 'Common period'")
    perf = pd.read_csv(MARTS / "asset_performance_common.csv")
    basket = pd.read_csv(MARTS / "basket_daily.csv")
    bsum = pd.read_csv(MARTS / "basket_summary.csv")
    prof = pd.read_csv(MARTS / "hourly_profile.csv")
    peg = pd.read_csv(MARTS / "usdt_peg_daily.csv")
    events = pd.read_csv(MARTS / "usdt_peg_events.csv")
    common = pd.Timestamp(fact.loc[fact["series"] == "SOL", "date"].min())

    data = {"updated": last["date"].strftime("%d %b %Y")}
    data["kpi"] = {"price": r(last["close"], 0), "drawdown": r(last["drawdown"]), "vol": r(last["vol_30d"]),
                   "regime": last["vol_regime"], "ath": r(bs["close"].max(), 0),
                   "ath_date": bs.loc[bs["close"].idxmax(), "date"].strftime("%d %b %Y"), "ret1y": r(last["return_365d"])}
    weekly = bs.set_index("date").resample("W").last().reset_index()
    data["btc"] = {**series(weekly, "date", "close", 2), "dd": [r(v) for v in weekly["drawdown"]],
                   "halvings": halv["halving_date"].tolist()}
    data["cycles"] = [{"cycle": int(c), **series(g, "days_since_halving", "index_100", 2)} for c, g in paths.groupby("cycle")]
    data["cycle_table"] = cycles[["cycle", "halving_date", "days_to_peak", "peak_multiple", "fall_from_peak", "days_peak_to_trough", "complete"]].round(3).to_dict("records")

    coins = {}
    for a in ASSETS:
        g = fact[(fact["series"] == a) & (fact["date"] >= common)].set_index("date")["close"]
        g = (g / g.iloc[0] * 100).resample("W").last().reset_index()
        coins[a] = {**series(g, "date", "close", 2), "color": COLORS[a], "name": NAMES[a]}
    data["coins"] = coins
    data["perf"] = perf.round(4).to_dict("records")
    data["sens"] = sens.round(4).to_dict("records")
    data["names"] = NAMES
    data["colors"] = COLORS
    b = {}
    for name, g in basket.groupby("portfolio", sort=False):
        g = g.assign(date=pd.to_datetime(g["date"])).set_index("date")[["value", "drawdown"]].resample("W").last().reset_index()
        b[name] = {**series(g, "date", "value", 2), "dd": [r(v) for v in g["drawdown"]]}
    data["basket"] = b
    data["basket_table"] = bsum.round(4).to_dict("records")
    p = prof[(prof["series"] == "BTC") & (prof["year"] >= 2021)]
    hours = p.groupby("hour_utc").apply(lambda g: np.average(g["mean_abs_return"], weights=g["hours"]), include_groups=False)
    data["hours"] = {"x": hours.index.tolist(), "y": [r(v, 5) for v in hours.values]}
    data["peg"] = {**series(peg, "date", "deviation_bp", 1), "lo": [r(v, 1) for v in peg["low_bp"]], "hi": [r(v, 1) for v in peg["high_bp"]]}
    data["peg_events"] = events.head(5).round(4).to_dict("records")
    data["common_start"] = common.strftime("%d %b %Y")

    rows = re.findall(r"^\| (.+?) \| (.+?) \| (.+?) \| (.*?) \|$", key, re.M)[1:]
    data["key"] = [list(x) for x in rows]

    OUT.mkdir(parents=True, exist_ok=True)
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (OUT / "index.html").write_text(html)
    print(f"site written: {OUT / 'index.html'} ({len(html) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
