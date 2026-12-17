# Methodology

## Data

| Series | Source | Quote | Coverage |
|---|---|---|---|
| `BTC_BS` | Bitstamp one-minute candles: the Kaggle *Bitcoin Historical Data* set (mczielinski, CC BY-SA 4.0), kept current by the public archive `ff137/bitstamp-btcusd-minute-data` (MIT) | USD | 1 Jan 2012 → |
| `BTC`, `ETH`, `BNB`, `XRP`, `SOL` | Binance public data files (`data.binance.vision`), monthly and daily one-minute files, each checked against its published SHA-256 | USDT | Aug 2017 (Solana Aug 2020) → |
| USDT/USD | Bitstamp public API, hourly candles | USD | Jun 2021 → |

Bitcoin appears twice on purpose: the Bitstamp series gives the long history (halving cycles back to 2012); the Binance series makes the five-coin comparison like for like (same exchange, same quote currency).

## Cleaning rules

1. Raw files are never changed.
2. Timestamps become UTC. Binance changed its timestamps from milliseconds to microseconds in 2025; both are read.
3. Candles stamped seconds off the minute (about 21,600 Binance rows in December 2017) are snapped to the minute; on a clash the candle with trades is kept.
4. Zero-volume and flat candles are kept: they are minutes with no trade.
5. Known Bitstamp outages and maintenance windows (published with the archive) are flagged, not removed.
6. No price is removed as an "outlier".
7. Every candle must satisfy Low ≤ Open, Close ≤ High with positive prices; the pipeline stops otherwise.

## From minutes to days

- Open = first minute's open, High = highest high, Low = lowest low, Close = last close, Volume = sum (prices are never averaged).
- A day counts when at least 95% of its minutes exist (Bitstamp days always have 1,440). The first day of a series is dropped if partial, and today is never used.
- Hourly candles need 57 of 60 minutes; no hourly return is computed across a gap.
- Volume is in US dollars: Binance's quote volume (USDT), Bitstamp's BTC volume valued at each minute's close.

## Measures

| Measure | Definition |
|---|---|
| Daily return | Close / previous close − 1 |
| Volatility (30 / 90 day) | Standard deviation of daily log returns × √365 (crypto trades every day) |
| Realized volatility | Square root of the sum of squared 5-minute log returns in the day, × √365 |
| All-time high, drawdown | Highest close so far; close / highest close so far − 1 |
| Drawdown episode | From the last high before a fall to the next new high; listed when the fall is 20% or more |
| VaR / CVaR 95% | 5th percentile of daily returns; average of the returns at or below it (historical, no normal assumption) |
| Volatility regime | 30-day volatility compared with the series' own full-history 25th / 75th / 95th percentiles: Low, Normal, High, Extreme |
| Halving cycle | From one halving to the next; peak = highest close in the first two years; trough = lowest close after the peak within the cycle |
| Crash day | A day Bitcoin (Binance) fell 5% or more |
| Up / down beta | Slope of a coin's daily return on Bitcoin's, using only Bitcoin's up days or only its down days |
| Calm / big-move correlation | Correlation on days Bitcoin moved less than 2% / 5% or more |
| Lead-lag | Correlation of a coin's hourly return with Bitcoin's return *k* hours earlier, by year |
| Baskets | Bitcoin only; 50/50 Bitcoin–Ethereum; five coins in equal parts. Rebalanced to target weights at the start of each month, from the first day all five trade |
| USDT peg | Daily close, lowest and highest hourly close in basis points from $1; hourly closes more than 10% from $1 are treated as broken prints and counted |

## Checks

- `tests/test_methods.py`: each method on small hand-made data (aggregation, partial days, drawdown episodes, regimes, basket rebalancing, lead-lag, peg).
- `tests/test_data.py`: the published tables (one row per day, OHLC rules, returns and drawdowns agree with prices, freshness, exchange agreement).
- `sql/04_checks.sql`: TimescaleDB aggregates hold every minute; SQL and Python agree on every day's OHLC, volume, return, drawdown and regime, and on every drawdown episode; old chunks are compressed.

## Limitations

- **Hindsight in the coin list.** The five coins are large today. Results for the baskets (especially their returns) would look different with the coins that were large in 2020.
- **USDT is not USD.** Binance prices are in USDT, which has traded up to 3% away from $1.
- **One exchange per series.** Prices differ slightly between exchanges; the Bitstamp–Binance Bitcoin gap is a few basis points on a typical day but larger in fast markets.
- **Thin early data.** About 95% of Bitstamp minutes in 2012 had no trade; early volume figures are not used for conclusions.
- **Full-history thresholds.** Regime thresholds use the whole history, so regimes describe the past rather than act as a live signal.
- **Few cycles.** Four halving cycles are too few to treat their shape as a rule.

Historical analysis for education and portfolio purposes. Not investment advice.
