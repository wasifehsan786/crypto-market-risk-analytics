# Data dictionary

All tables are in `data/marts`, written by `python -m cryptorisk.pipeline` and read by the Power BI report, the site and the notebooks. Dates are UTC days; returns and shares are fractions (0.05 = 5%).

Series ids: `BTC_BS` = Bitcoin on Bitstamp in USD since 2012; `BTC`, `ETH`, `BNB`, `XRP`, `SOL` = Binance in USDT.

## fact_daily.csv.gz — one row per series and complete day

| Column | Meaning |
|---|---|
| series, asset | Series id; coin code |
| date | UTC day |
| open, high, low, close | First open, highest high, lowest low, last close of the day's minutes |
| volume_usd | Traded value in US dollars (USDT on Binance) |
| minutes, coverage, low_coverage | Minutes present; share of 1,440; true below 95% |
| return, log_return | Close-to-close return; natural log of close / previous close |
| return_7d … return_365d | Close-to-close return over 7, 30, 90, 365 days |
| ma_50d, ma_200d, above_ma200 | Moving averages of the close; 1 when close ≥ 200-day average |
| vol_30d, vol_90d | Standard deviation of daily log returns × √365 |
| realized_vol | Volatility from 5-minute returns inside the day, annualised |
| ath, drawdown | Highest close so far; close / ath − 1 |
| range_pct | (High − low) / open |
| volume_ratio_30d | Volume / its 30-day average |
| vol_regime | Low / Normal / High / Extreme (see methodology) |
| trend_regime | Above or below the 200-day average |
| halving_cycle, days_since_halving | Bitcoin halving cycle number (1–4) and days since it began |
| corr_btc_90d, beta_btc_90d | 90-day correlation and beta of daily log returns with Binance Bitcoin (other coins only) |
| outage_minutes | Minutes inside published Bitstamp outages (Bitstamp only) |
| return_bin | Daily return in whole percent, capped at −20 and +20 (for the histogram) |

## Other tables

| Table | Grain | Main columns |
|---|---|---|
| dim_series | series | asset, name, source, quote, role, colour, first and last date |
| dim_halving | halving | halving_date, block_height, reward_btc, cycle |
| monthly_returns | series × month | month_start, year, month, month_return |
| yearly_returns | series × year | year_return, full_year |
| drawdown_episodes | series × fall of 20% or more | peak, trough and recovery dates and closes, depth, days to trough, days to recover, rank |
| regime_spells | series × run of one regime | regime, start, end, days |
| regime_summary | series × regime | days, mean and median return, positive days, daily volatility, worst day, average run length, thresholds |
| halving_paths | cycle × day | days_since_halving, index_100 (Bitcoin close, 100 on the halving day) |
| halving_cycles | cycle | price at halving, peak date and multiple, fall after the peak, days to peak and to trough |
| asset_performance_common | coin | total return, CAGR, volatility, max drawdown, best/worst day, VaR, CVaR, positive days — common period |
| btc_sensitivity | coin × period | correlation, beta, up and down beta, crash-day moves, calm and big-move correlation |
| crash_days | coin | average move on Bitcoin crash days, share falling more than Bitcoin, calm/big correlation, betas |
| correlation_matrix | coin × coin | correlation of daily log returns, common period |
| lead_lag | coin × year × lag | correlation of the coin's hourly return with Bitcoin's k hours earlier |
| eth_btc | day | Ethereum price in Bitcoin |
| basket_daily | basket × day | return, value (100 at start), drawdown |
| basket_summary | basket | the performance measures above plus average move on Bitcoin crash days |
| hourly_profile | series × year × weekday × UTC hour | hours, mean absolute and mean hourly return, share of the day's volume, session |
| usdt_peg_daily | day | close, lowest and highest hourly close, deviations in basis points, broken prints removed |
| usdt_peg_events | episode | runs of days more than 50 bp from $1: start, end, lowest and highest price, direction |
| exchange_check | day | Bitstamp USD close, Binance USDT close, gap in basis points |
| data_quality | series × year | minutes, expected minutes, missing, zero-volume, flat, outage minutes, candles re-timed |
