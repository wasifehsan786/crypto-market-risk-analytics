# Data model

## Pipeline

```mermaid
flowchart LR
  A[Bitstamp BTC/USD minutes<br/>Kaggle set + public archive] --> C[clean.py<br/>checks, outages, re-timing]
  B[Binance USDT minutes<br/>5 coins, SHA-256 checked] --> C
  U[Bitstamp USDT/USD hours] --> M
  C --> P[(minute Parquet)]
  P --> R[bars.py<br/>hourly and daily candles,<br/>realized volatility]
  R --> M[marts.py + analysis.py<br/>features, drawdowns, regimes,<br/>cycles, cross-asset, baskets]
  M --> D[(data/marts CSV)]
  P --> T[(PostgreSQL + TimescaleDB<br/>hypertable, aggregates)]
  D --> T
  T --> K{SQL vs Python checks}
  D --> PBI[Power BI report]
  D --> S[GitHub Pages site]
  D --> N[Notebooks]
```

## Warehouse (PostgreSQL + TimescaleDB)

| Object | Kind | Purpose |
|---|---|---|
| `market.candle_1m` | Hypertable, 30-day chunks, compressed after 30 days (segmented by series) | All one-minute candles, about 30 million rows |
| `market.candle_1h` | Continuous aggregate on `candle_1m` | Hourly candles (first/last by time, not averages) |
| `market.candle_1d` | Continuous aggregate on `candle_1h` | Daily candles: an aggregate built on an aggregate |
| `market.v_daily` | View | Complete days, returns (LAG), running high and drawdown (window functions) |
| `market.v_volatility`, `market.v_vol_regime` | Views | 30-day volatility; regime from `percentile_cont` thresholds |
| `market.v_monthly_returns` | View | Month-end closes with `DISTINCT ON`, month-on-month return |
| `market.v_extreme_days` | View | Ten best and worst days per series with `RANK` |
| `market.v_drawdown_episodes` | View | Gaps-and-islands: each fall from a high to the next high |
| `market.v_btc_crash_days` | View | Other coins on Bitcoin's −5% days (self-join) |
| `market.v_hour_of_day` | View | Average size of the hourly move by UTC hour and year |
| `market.v_halving_cycles` | View | Bitcoin indexed to 100 on each halving (`FIRST_VALUE`) |
| `mart.fact_daily`, `mart.drawdown_episodes` | Tables | The Python results, loaded so `04_checks.sql` can compare them with SQL |

## Power BI model

```mermaid
erDiagram
  Series ||--o{ Daily : series
  Dates ||--o{ Daily : date
  Series ||--o{ Monthly : series
  Series ||--o{ Yearly : series
  Series ||--o{ Episodes : series
  Series ||--o{ Regimes : series
  Series ||--o{ Hours : series
  Series ||--o{ Crash : series
  Series ||--o{ Quality : series
  Series ||--o{ Perf : series
  Dates ||--o{ Baskets : date
  Dates ||--o{ Peg : date
```

`Period` (7 days … All) and `Insights` are small tables with no relationships, used by slicers and the findings list. Coin measures default to Bitcoin (Bitstamp) when no single coin is picked, so clearing the filters never leaves the page empty.
