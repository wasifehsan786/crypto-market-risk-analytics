# Key numbers

Written by `python -m cryptorisk.pipeline` from the data in `data/marts`. Every number in the README, the site and the Power BI report comes from this table.

| Topic | Measure | Value | Note |
|---|---|---|---|
| Data | Bitcoin history (Bitstamp, USD) | 02 Jan 2012 – 16 Dec 2026 | 5,463 complete days |
| Data | Bitcoin (Binance, USDT) | 18 Aug 2017 – 16 Dec 2026 | 3,408 days |
| Data | Ethereum (Binance, USDT) | 18 Aug 2017 – 16 Dec 2026 | 3,408 days |
| Data | BNB (Binance, USDT) | 07 Nov 2017 – 16 Dec 2026 | 3,327 days |
| Data | XRP (Binance, USDT) | 05 May 2018 – 16 Dec 2026 | 3,148 days |
| Data | Solana (Binance, USDT) | 12 Aug 2020 – 16 Dec 2026 | 2,318 days |
| Data | Common period for comparisons | from 12 Aug 2020 | first day all five coins trade |
| Data | Bitstamp vs Binance Bitcoin close, typical gap | 6.1 bp | 95% of days within 82 bp |
| Bitcoin | Latest close | $43,976 | 16 Dec 2026 |
| Bitcoin | All-time high close | $124,728 | 06 Oct 2025 |
| Bitcoin | Below all-time high | -64.7% | latest day; 1-year return -49.9% |
| Bitcoin | Deepest drawdown | -84.9% | 14 Jan 2015 |
| Bitcoin | 30-day volatility (annualised) | 84.5% | regime: High |
| Bitcoin | Days above the 200-day average | 61.8% | share of days with a 200-day average |
| Halving cycles | Cycle 1 (halving 28 Nov 2012) | peak ×92.6 after 371 days | then -84.9% over 406 days |
| Halving cycles | Cycle 2 (halving 09 Jul 2016) | peak ×29.6 after 525 days | then -83.4% over 364 days |
| Halving cycles | Cycle 3 (halving 11 May 2020) | peak ×7.9 after 546 days | then -76.7% over 378 days |
| Halving cycles | Cycle 4 (halving 20 Apr 2024) | peak ×1.9 after 534 days | then -65.5% over 425 days (cycle still running) |
| Coins, common period | Bitcoin | volatility 57%, max drawdown -77% | worst day -15.4%, CAGR +24% |
| Coins, common period | Ethereum | volatility 77%, max drawdown -79% | worst day -27.7%, CAGR +22% |
| Coins, common period | BNB | volatility 80%, max drawdown -71% | worst day -34.1%, CAGR +61% |
| Coins, common period | XRP | volatility 103%, max drawdown -83% | worst day -41.6%, CAGR +16% |
| Coins, common period | Solana | volatility 113%, max drawdown -96% | worst day -42.2%, CAGR +52% |
| Link to Bitcoin | Ethereum | correlation 0.81, beta 1.09 | down-day beta 1.18 vs up-day 0.91; calm-day correlation 0.53, big-move days 0.91 |
| Link to Bitcoin | BNB | correlation 0.64, beta 0.90 | down-day beta 1.11 vs up-day 0.69; calm-day correlation 0.34, big-move days 0.76 |
| Link to Bitcoin | XRP | correlation 0.57, beta 1.02 | down-day beta 1.19 vs up-day 0.78; calm-day correlation 0.26, big-move days 0.80 |
| Link to Bitcoin | Solana | correlation 0.58, beta 1.14 | down-day beta 1.14 vs up-day 0.85; calm-day correlation 0.38, big-move days 0.71 |
| Crash days | Bitcoin days down 5% or more (common period) | 95 | average Bitcoin move -7.4% |
| Crash days | Ethereum | average -8.6% | fell more than Bitcoin on 69% of them |
| Crash days | BNB | average -7.8% | fell more than Bitcoin on 54% of them |
| Crash days | XRP | average -8.0% | fell more than Bitcoin on 57% of them |
| Crash days | Solana | average -8.4% | fell more than Bitcoin on 66% of them |
| Baskets | Bitcoin only | volatility 57%, max drawdown -77% | worst day -15.4%, average on Bitcoin crash days -7.4%, CAGR +23% |
| Baskets | Bitcoin + Ethereum | volatility 64%, max drawdown -76% | worst day -22.7%, average on Bitcoin crash days -8.0%, CAGR +26% |
| Baskets | Equal-weight 5 coins | volatility 72%, max drawdown -79% | worst day -30.4%, average on Bitcoin crash days -8.1%, CAGR +61% |
| Baskets | Period | from 13 Aug 2020 | rebalanced monthly; coins chosen for their size today (hindsight) |
| USDT peg | Days with a close within 0.1% of $1 | 86.6% | 10 Jun 2021 – 16 Dec 2026 |
| USDT peg | Largest move away from $1 (hourly close) | 300 bp | 12 May 2022 |
| USDT peg | Broken prints removed | 1 | hourly closes more than 10% from $1 |
