# Findings memo

**To:** risk and treasury teams holding crypto  
**Question:** does holding other coins next to Bitcoin reduce risk?  
**Data:** one-minute prices, Bitcoin since January 2012 (Bitstamp) and five coins since August 2020 (Binance, USDT), to 16 December 2026. Exact figures are in [key_numbers.md](key_numbers.md).

## Answer

No, not when it matters. On the 95 days since August 2020 when Bitcoin fell 5% or more, Ethereum, BNB, XRP and Solana each fell further than Bitcoin on 54–69% of those days. Their correlation with Bitcoin rises from 0.26–0.53 on calm days to 0.71–0.91 on big-move days, and every one of them moves more per 1% of Bitcoin on its down days than on its up days.

An equal five-coin basket, rebalanced monthly, had **higher** volatility than Bitcoin alone (72% vs 57% a year), a worse worst day (−30.4% vs −15.4%) and about the same deepest fall (−79% vs −77%). It earned more, but only because it holds BNB and Solana, picked here because they are large today; that choice was not available in 2020.

## Supporting findings

1. **Bitcoin's falls are deep and slow.** Three falls of more than 75% since 2013, each taking about a year to reach the low and one to two more years to recover. On 16 December 2026 Bitcoin closed at $43,976, 64.7% below its October 2025 high.
2. **The halving cycles repeat their timing but not their size.** In the last three cycles the peak came 525–546 days after the halving and the low 364–425 days after the peak; the peak multiple fell from ×93 to ×30, ×7.9 and ×1.9. Four cycles are too few to treat as a rule.
3. **Tail risk is fat.** Daily returns have excess kurtosis near 15. Historical one-day VaR at 95% is −5.7%, and the average of the worst 5% of days is −9.2%.
4. **Moves cluster in the US morning.** The largest hourly moves for all five coins come at 13:00–15:00 UTC; weekend hours move 20–33% less than weekday hours. At the hourly level the coins move in the same hour: no coin reliably follows Bitcoin an hour later.
5. **USDT is close to, not equal to, $1.** It closed within 0.1% of $1 on 87% of days, but traded at $0.97 during the Terra collapse (May 2022), $0.9855 after FTX (November 2022) and $1.015 during the USDC scare (March 2023).

## Recommendations

- Treat Bitcoin and the large coins as one risk factor when sizing positions and stress tests: model a Bitcoin crash day as hitting every coin at least as hard.
- Use historical VaR/CVaR and drawdown limits rather than normal-distribution limits; the normal curve badly understates crypto's tails.
- Size exposure for recoveries measured in years, not months.
- Watch the US morning: liquidity and limits should be strongest around 13:00–15:00 UTC.
- When reporting in USDT, show the USDT/USD rate alongside; in stress periods it moves by whole percentage points.

## Caveats

Historical description only, not a forecast or investment advice. Coin choice carries hindsight; Binance prices are in USDT; regime thresholds use the full history. See [methodology.md](methodology.md).
