# Crypto Market Risk Analytics

**Does holding other coins next to Bitcoin reduce risk?** This project tests that with 30 million one-minute prices: Bitcoin since 2012, plus Ethereum, BNB, XRP and Solana. It covers the pipeline, a TimescaleDB warehouse, the analysis, a Power BI report and a public site.

[![CI](https://github.com/wasifehsan786/crypto-market-risk-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/wasifehsan786/crypto-market-risk-analytics/actions/workflows/ci.yml)
[![Monthly refresh](https://github.com/wasifehsan786/crypto-market-risk-analytics/actions/workflows/refresh.yml/badge.svg)](https://github.com/wasifehsan786/crypto-market-risk-analytics/actions/workflows/refresh.yml)

**Live site:** https://wasifehsan786.github.io/crypto-market-risk-analytics/

![Power BI overview](images/pbi_overview.png)

## The answer

**No, not when it matters.** The test covers the 95 days since August 2020 when Bitcoin fell 5% or more:

- **Other coins fell further.** On those days each of the other coins dropped more than Bitcoin 54–69% of the time.
- **Coins move together under stress.** Correlation with Bitcoin rises from 0.26–0.53 on calm days to 0.71–0.91 on big-move days.
- **A five-coin basket was riskier.** An equal five-coin basket, rebalanced monthly, had higher volatility than Bitcoin alone (72% vs 57%) and a worse worst day (−30.4% vs −15.4%). Its deepest fall was about the same (−79% vs −77%).

| Basket (from Aug 2020) | Volatility | Deepest fall | Worst day | Avg on Bitcoin crash days | CAGR |
|---|---|---|---|---|---|
| Bitcoin only | 57% | −77% | −15.4% | −7.4% | +23% |
| Bitcoin + Ethereum | 64% | −76% | −22.7% | −8.0% | +26% |
| Equal-weight 5 coins | 72% | −79% | −30.4% | −8.1% | +61% |

The basket's higher return comes from holding BNB and Solana. They were picked because they are large today, which no one could know in 2020. The full answer and recommendations are in the [findings memo](docs/findings_memo.md).

## Key findings

1. **Deep, slow falls.** Bitcoin has fallen more than 75% three times since 2013. Each time took about a year to reach the low and one to two more years to recover. On 16 Dec 2026 it closed at $43,976, 64.7% below its October 2025 high.
2. **Halving cycles keep their timing but lose their size.** In the last three cycles the peak came 525–546 days after the halving. The peak multiple shrank each cycle: ×93, ×30, ×7.9, ×1.9.
3. **Fat tails.** One-day VaR (95%) is −5.7%, and the average of the worst 5% of days is −9.2%.
4. **US morning moves most.** The largest hourly moves for every coin come at 13:00–15:00 UTC. Weekend hours move 20–33% less.
5. **USDT is close to, not equal to, $1.** It closed within 0.1% of $1 on 87% of days. It fell to $0.97 during the Terra collapse in May 2022.

Every figure comes from [docs/key_numbers.md](docs/key_numbers.md), which the pipeline rewrites on each refresh.

## Power BI report

`powerbi/Crypto_Market_Risk.pbix` is one report with seven pages, styled like a trading terminal (green for up, red for down, blue for what you can click):

- **Ticker strip and coin selector.** A live-style ticker shows each coin's last close and 24-hour move; every page follows the selector and falls back to Bitcoin.
- **Interaction.** Drill-through to a coin profile, hover tooltips, dynamic titles and a Reset button.
- **Data source.** The report loads the published tables in `data/marts` straight from GitHub, so it refreshes with the repo.

| Overview | Price & trends | Returns |
|---|---|---|
| ![](images/pbi_overview.png) | ![](images/pbi_price.png) | ![](images/pbi_returns.png) |
| **Risk & drawdowns** | **Halving cycles & regimes** | **Five coins vs Bitcoin** |
| ![](images/pbi_risk.png) | ![](images/pbi_cycles.png) | ![](images/pbi_coins.png) |
| **Intraday, USDT & data** | **Coin profile (drill-through, Ethereum)** | |
| ![](images/pbi_intraday.png) | ![](images/pbi_profile.png) | |

Measures are documented in [docs/measures.md](docs/measures.md) and the model in [docs/data_model.md](docs/data_model.md).

## How it works

```mermaid
flowchart LR
    A[Bitstamp BTC/USD<br/>1-minute, 2012+] --> C[download.py<br/>checksums]
    B[Binance spot<br/>1-minute, 5 coins] --> C
    U[Bitstamp USDT/USD<br/>hourly] --> C
    C --> D[clean.py<br/>checks, outages, off-minute fixes]
    D --> E[bars.py<br/>hourly + daily bars]
    E --> F[features.py + analysis.py]
    F --> G[data/marts<br/>published tables]
    D --> H[(PostgreSQL +<br/>TimescaleDB)]
    G --> I[Power BI report]
    G --> J[GitHub Pages site]
    G --> K[Notebooks]
```

| Layer | What it does |
|---|---|
| **Pipeline** (`src/cryptorisk`) | Downloads the data and checks Binance files against their SHA-256 checksums. Checks every minute: no duplicates, prices > 0, valid OHLC. Flags exchange outages and builds hourly and daily bars. A day counts only if 95% of its minutes are present. |
| **Warehouse** (`sql/`) | Loads all minutes into a TimescaleDB hypertable. Continuous aggregates build hourly and daily candles, and compression keeps storage small. Analysis views cover volatility regimes, drawdown episodes (gaps-and-islands), crash days, hour-of-day and halving cycles. `04_checks.sql` checks that the SQL results match the Python results. |
| **Tests and CI** (`tests/`, `.github/workflows`) | 19 tests cover the methods and the published tables. On every push, CI rebuilds the warehouse from scratch in the official TimescaleDB image. |
| **Refresh** | A monthly workflow downloads new data, rebuilds the tables and key numbers, and republishes the site. |
| **Notebooks** (`notebooks/`) | 01 data quality · 02 Bitcoin history · 03 five coins vs Bitcoin · 04 intraday and sessions. |
| **Docs** (`docs/`) | [How it works](docs/how_it_works.md) (one page), project definition, methodology, data dictionary, data model, measures, findings memo, key numbers. |
| **Presentation** (`presentation/`) | A short deck for a risk committee. |

## Run it

```bash
pip install -r requirements.txt
python -m cryptorisk.pipeline --download     # download, check, build data/marts and docs/key_numbers.md
pytest -q                                    # method and data tests
# optional warehouse (needs PostgreSQL with TimescaleDB, PG* environment variables set)
python -m cryptorisk.load_db
```

The first download is about 3 GB of one-minute files. Later runs fetch only new months.

## Data

| Source | Coverage | Licence |
|---|---|---|
| Bitstamp BTC/USD one-minute ([ff137/bitstamp-btcusd-minute-data](https://github.com/ff137/bitstamp-btcusd-minute-data), extending [Kaggle mczielinski/bitcoin-historical-data](https://www.kaggle.com/datasets/mczielinski/bitcoin-historical-data)) | Jan 2012 → | MIT / CC BY-SA 4.0 |
| [Binance public market data](https://data.binance.vision) spot klines, BTC ETH BNB XRP SOL vs USDT | Aug 2017 → | Binance public data terms |
| [Bitstamp API](https://www.bitstamp.net/api/) USDT/USD hourly | Jun 2021 → | Bitstamp API terms |

The data checks and fixes are listed in [data/README.md](data/README.md) and in the first notebook.

## Limits

This is a historical description, not a forecast or investment advice. The choice of coins carries hindsight. Binance prices are in USDT, not dollars. Regime thresholds use the full history. Details are in [docs/methodology.md](docs/methodology.md).

---

**Wasif Ehsan** · [LinkedIn](https://www.linkedin.com/in/wasif-ehsan/) · [GitHub](https://github.com/wasifehsan786)
