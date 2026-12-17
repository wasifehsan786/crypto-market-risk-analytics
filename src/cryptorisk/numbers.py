"""Write docs/key_numbers.md: every number quoted in the README, site and dashboard comes from here."""
from __future__ import annotations

import pandas as pd

from .config import ASSETS, DOCS


def _pct(x, d=1):
    return f"{x:+.{d}%}" if x < 0 or x > 0 else f"{x:.{d}%}"


def _p(x, d=1):
    return f"{x:.{d}%}"


def _d(t):
    return pd.Timestamp(t).strftime("%d %b %Y")


def write(r: dict) -> None:
    daily, sens, basket, cycles = r["daily"], r["sensitivity"], r["basket"], r["cycles"]
    bs = daily["BTC_BS"]
    last = bs.iloc[-1]
    peak = bs.loc[bs["close"].idxmax()]
    ep = bs.sort_values("drawdown").iloc[0]
    rows = []

    def add(topic, measure, value, note=""):
        rows.append((topic, measure, value, note))

    add("Data", "Bitcoin history (Bitstamp, USD)", f"{_d(bs['date'].min())} – {_d(last['date'])}", f"{len(bs):,} complete days")
    for a in ASSETS:
        d = daily[a]
        add("Data", f"{ASSETS[a]['name']} (Binance, USDT)", f"{_d(d['date'].min())} – {_d(d['date'].iloc[-1])}", f"{len(d):,} days")
    add("Data", "Common period for comparisons", f"from {_d(r['common_start'])}", "first day all five coins trade")
    x = r["exchange"]
    add("Data", "Bitstamp vs Binance Bitcoin close, typical gap", f"{x['gap_bp'].abs().median():.1f} bp", f"95% of days within {x['gap_bp'].abs().quantile(0.95):.0f} bp")

    add("Bitcoin", "Latest close", f"${last['close']:,.0f}", _d(last["date"]))
    add("Bitcoin", "All-time high close", f"${peak['close']:,.0f}", _d(peak["date"]))
    add("Bitcoin", "Below all-time high", _pct(last["drawdown"]), f"latest day; 1-year return {_pct(last['return_365d'])}")
    add("Bitcoin", "Deepest drawdown", _pct(ep["drawdown"]), f"{_d(ep['date'])}")
    add("Bitcoin", "30-day volatility (annualised)", _p(last["vol_30d"]), f"regime: {last['vol_regime']}")
    add("Bitcoin", "Days above the 200-day average", _p(bs["above_ma200"].mean()), "share of days with a 200-day average")

    for _, c in cycles.iterrows():
        add("Halving cycles", f"Cycle {c['cycle']} (halving {_d(c['halving_date'])})",
            f"peak ×{c['peak_multiple']:.1f} after {c['days_to_peak']} days",
            f"then {_pct(c['fall_from_peak'])} over {c['days_peak_to_trough']} days" + ("" if c["complete"] else " (cycle still running)"))

    perf = r["asset_perf"].set_index("series")
    for a in ASSETS:
        p = perf.loc[a]
        add("Coins, common period", ASSETS[a]["name"], f"volatility {_p(p['volatility'], 0)}, max drawdown {_pct(p['max_drawdown'], 0)}",
            f"worst day {_pct(p['worst_day'])}, CAGR {_pct(p['cagr'], 0)}")
    s = sens.set_index("asset")
    for a in [x for x in ASSETS if x != "BTC"]:
        q = s.loc[a]
        add("Link to Bitcoin", ASSETS[a]["name"], f"correlation {q['correlation']:.2f}, beta {q['beta']:.2f}",
            f"down-day beta {q['down_beta']:.2f} vs up-day {q['up_beta']:.2f}; calm-day correlation {q['corr_calm_days']:.2f}, big-move days {q['corr_big_move_days']:.2f}")
    crash = s.iloc[0]
    add("Crash days", "Bitcoin days down 5% or more (common period)", f"{int(crash['crash_days'])}", f"average Bitcoin move {_pct(crash['avg_btc_on_crash_days'])}")
    for a in [x for x in ASSETS if x != "BTC"]:
        q = s.loc[a]
        add("Crash days", ASSETS[a]["name"], f"average {_pct(q['avg_on_crash_days'])}", f"fell more than Bitcoin on {_p(q['fell_more_than_btc_on_crash_days'], 0)} of them")

    b = basket.set_index("portfolio")
    for name in b.index:
        q = b.loc[name]
        add("Baskets", name, f"volatility {_p(q['volatility'], 0)}, max drawdown {_pct(q['max_drawdown'], 0)}",
            f"worst day {_pct(q['worst_day'])}, average on Bitcoin crash days {_pct(q['avg_on_btc_crash_days'])}, CAGR {_pct(q['cagr'], 0)}")
    add("Baskets", "Period", f"from {_d(r['basket_start'])}", "rebalanced monthly; coins chosen for their size today (hindsight)")

    if r.get("peg") is not None:
        peg = r["peg"]
        worst = peg.loc[peg["max_abs_bp"].idxmax()]
        add("USDT peg", "Days with a close within 0.1% of $1", _p((peg["deviation_bp"].abs() <= 10).mean()), f"{_d(peg['date'].min())} – {_d(peg['date'].max())}")
        add("USDT peg", "Largest move away from $1 (hourly close)", f"{worst['max_abs_bp']:.0f} bp", _d(worst["date"]))
        add("USDT peg", "Broken prints removed", f"{int(peg['bad_prints'].sum())}", "hourly closes more than 10% from $1")

    md = ["# Key numbers", "",
          "Written by `python -m cryptorisk.pipeline` from the data in `data/marts`. Every number in the README, the site and the "
          "Power BI report comes from this table.", "",
          "| Topic | Measure | Value | Note |", "|---|---|---|---|"]
    md += [f"| {t} | {m} | {v} | {n} |" for t, m, v, n in rows]
    DOCS.mkdir(exist_ok=True)
    (DOCS / "key_numbers.md").write_text("\n".join(md) + "\n")
