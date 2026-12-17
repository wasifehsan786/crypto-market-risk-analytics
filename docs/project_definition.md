# Project definition

## Business question

**Does holding other coins next to Bitcoin reduce risk?**

People who already hold Bitcoin are often told to "diversify" into other large coins. This project tests that advice on the historical record: how the five largest non-stablecoin cryptocurrencies behaved against Bitcoin, especially on the days that cause the biggest losses.

## Who it is for

| User | What they need |
|---|---|
| Risk analyst at a crypto fund or exchange | Drawdowns, tail risk (VaR, CVaR), volatility regimes and how coins move together under stress |
| Treasury or finance team holding crypto | Whether a mix of coins lowers the size of the worst days compared with Bitcoin alone |
| Research / content team | Reliable long-run facts (halving cycles, intraday patterns, USDT's peg) with the method and data checks shown |

## Questions answered

1. How has Bitcoin behaved since 2012: returns, tail risk, drawdowns and recoveries?
2. Do the halving cycles show a repeatable shape, and how is it changing?
3. How volatile is each coin, and how deep were its falls, over the same period?
4. How closely do the other coins follow Bitcoin, on calm days and on crash days?
5. Does an equal mix of five coins, or Bitcoin plus Ethereum, fall less than Bitcoin alone?
6. When during the day and week do prices move most?
7. How far has USDT, the currency the coins are priced in, moved away from $1?
8. How good is the data, and what had to be fixed?

## Scope

| In | Out |
|---|---|
| Bitcoin (Bitstamp, USD, since Jan 2012); Bitcoin, Ethereum, BNB, XRP, Solana (Binance, USDT) | Stablecoins as investments (USDT is used only for the peg check) |
| One-minute candles turned into hourly and daily candles | Order books, on-chain data, derivatives |
| Historical description: returns, risk, regimes, cycles, correlations | Price forecasts, trading signals, investment advice |

## Deliverables

| Deliverable | Where |
|---|---|
| Pipeline with data checks and monthly refresh | `src/cryptorisk`, `.github/workflows` |
| PostgreSQL + TimescaleDB warehouse, built and checked in CI | `sql/` |
| Four analysis notebooks | `notebooks/` |
| Power BI report, seven pages | `powerbi/Crypto_Market_Risk.pbix` |
| Public findings page | GitHub Pages |
| Presentation | `presentation/` |
| Documents | this folder |

## Acceptance criteria

- Every daily candle, return, drawdown, drawdown episode and volatility regime is computed twice, in Python and in SQL, and the build fails if they differ.
- No partial day is used; every candle obeys Low ≤ Open, Close ≤ High.
- Every number in the README, site and report comes from `docs/key_numbers.md`, written by the pipeline.
- The data refreshes itself each month without manual steps.
