# Data

Only `data/marts/` is kept in the repo. These are the small published tables the report, site and notebooks read. `data/raw/` (about 3 GB of one-minute files) and `data/processed/` are rebuilt by `python -m cryptorisk.pipeline --download` and are not committed.

## Sources

| Series | Source | Unit | From | Licence |
|---|---|---|---|---|
| `BTC_BS` | Bitstamp BTC/USD one-minute candles, from [ff137/bitstamp-btcusd-minute-data](https://github.com/ff137/bitstamp-btcusd-minute-data). That archive extends [Kaggle mczielinski/bitcoin-historical-data](https://www.kaggle.com/datasets/mczielinski/bitcoin-historical-data) with daily updates. | USD | 1 Jan 2012 | MIT (archive) / CC BY-SA 4.0 (Kaggle data) |
| `BTC`, `ETH`, `BNB`, `XRP`, `SOL` | [Binance public market data](https://data.binance.vision), spot klines, 1m, monthly files plus daily files for the current month | USDT | Aug 2017 (SOL Aug 2020) | Binance public data |
| USDT/USD | [Bitstamp API](https://www.bitstamp.net/api/) `ohlc/usdtusd`, hourly | USD | Jun 2021 | Bitstamp API terms |

## Checks and fixes

| Check | Result |
|---|---|
| Binance file integrity | Every zip is checked against its published SHA-256 `.CHECKSUM` file |
| Duplicate, unsorted or off-minute timestamps | None after cleaning. 21,602 rows each for BTC, ETH and BNB (Dec 2017) were stamped a few seconds off the minute; they were snapped to the minute, keeping the row with more trades |
| Timestamp unit | Binance moved from milliseconds to microseconds in 2025; both are read correctly |
| Prices and OHLC | No zero or negative prices, no negative volume, high ≥ open/close ≥ low on every row |
| Bitstamp outages | 38,174 minutes inside published outage windows are flagged, not removed |
| Complete days | A day is used only if 95% of its minutes are present; the partial first day and the current day are dropped |
| Bitstamp vs Binance Bitcoin | Typical daily close gap 6.1 bp; 95% of days within 82 bp |
| USDT/USD | Hourly closes only; one broken print more than 10% from $1 removed |

The per-year profile is in `marts/data_quality.csv` and in notebook 01.

## Published tables (`marts/`)

| File | Grain | Used for |
|---|---|---|
| `dim_series.csv`, `dim_halving.csv` | series, halving | Lookups |
| `fact_daily.csv.gz` | series × day | Prices, returns, volatility, drawdown, regimes, 90-day correlation and beta |
| `monthly_returns.csv`, `yearly_returns.csv` | series × month / year | Return heatmap and yearly bars |
| `drawdown_episodes.csv`, `regime_spells.csv`, `regime_summary.csv` | episode / spell / regime | Risk page |
| `halving_paths.csv`, `halving_cycles.csv` | cycle × day / cycle | Cycles page |
| `btc_sensitivity.csv`, `correlation_matrix.csv`, `crash_days.csv`, `lead_lag.csv`, `eth_btc.csv` | coin | Coins page |
| `basket_daily.csv`, `basket_summary.csv`, `asset_performance_common.csv` | basket × day / basket / coin | Basket test |
| `hourly_profile.csv` | series × year × weekday × hour | Intraday page |
| `usdt_peg_daily.csv`, `usdt_peg_events.csv` | day / event | USDT peg |
| `data_quality.csv`, `exchange_check.csv` | series × year / day | Data checks |

Column definitions are in [docs/data_dictionary.md](../docs/data_dictionary.md).
