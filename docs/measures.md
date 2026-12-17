# Power BI measures

The report's measures, grouped as in the model's display folders (text measures for KPI lines and dynamic titles are not listed).

Coin measures are wrapped in `CALCULATE ( …, TREATAS ( { [Sel Series] }, Series[series] ) )`: they follow the coin slicer, and fall back to Bitcoin (Bitstamp) when no single coin is picked, so Reset never leaves a page empty.

## Selection

| Measure | What it shows | DAX |
|---|---|---|
| Sel Series | Series id in use: the coin picked, or Bitcoin (Bitstamp) when none is picked. | `IF ( HASONEVALUE ( Series[series] ), VALUES ( Series[series] ), "BTC_BS" )` |
| Coin |  | `CALCULATE ( SELECTEDVALUE ( Series[Coin] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Coin Name |  | `CALCULATE ( SELECTEDVALUE ( Series[name] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Coin Colour |  | `CALCULATE ( SELECTEDVALUE ( Series[color] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Period Days | Days in the period picked on the Price page (All when none). | `SELECTEDVALUE ( Period[Days], 99999 )` |
| Period Label |  | `SELECTEDVALUE ( Period[Period], "All" )` |

## Price

| Measure | What it shows | DAX |
|---|---|---|
| Latest Date | Last complete UTC day in the data. | `CALCULATE ( CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Latest Close | Close on the last complete day. | `CALCULATE ( VAR d = CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ) RETURN CALCULATE ( MAX ( Daily[close] ), ALL ( Dates ), Daily[date] = d ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Price | Daily close. | `CALCULATE ( AVERAGE ( Daily[close] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| ATH | Highest daily close ever. | `CALCULATE ( CALCULATE ( MAX ( Daily[close] ), ALL ( Dates ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| ATH Date |  | `CALCULATE ( VAR a = CALCULATE ( MAX ( Daily[close] ), ALL ( Dates ) ) RETURN CALCULATE ( MIN ( Daily[date] ), ALL ( Dates ), Daily[close] = a ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Running ATH | Highest close up to each day. | `CALCULATE ( AVERAGE ( Daily[ath] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| MA 50 | 50-day moving average of the close. | `CALCULATE ( AVERAGE ( Daily[ma_50d] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| MA 200 | 200-day moving average of the close. | `CALCULATE ( AVERAGE ( Daily[ma_200d] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Below ATH | How far the latest close is below the highest close. | `DIVIDE ( [Latest Close], [ATH] ) - 1` |
| Return 1Y | Close-to-close return over the last 365 days. | `CALCULATE ( VAR d = CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ) RETURN CALCULATE ( MAX ( Daily[return_365d] ), ALL ( Dates ), Daily[date] = d ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Above 200D Share | Share of days the close was at or above its 200-day average. | `CALCULATE ( DIVIDE ( CALCULATE ( SUM ( Daily[above_ma200] ) ), CALCULATE ( COUNT ( Daily[above_ma200] ) ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Volume USD | Traded value in US dollars (USDT on Binance). | `CALCULATE ( SUM ( Daily[volume_usd] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Gap to 200D | Close compared with its 200-day average. | `DIVIDE ( [Price], [MA 200] ) - 1` |

## Period (Price page)

| Measure | What it shows | DAX |
|---|---|---|
| In Period | 1 for dates inside the period picked. | `IF ( MAX ( Dates[Date] ) > [Latest Date] - [Period Days], 1 )` |
| Price P |  | `IF ( [In Period] = 1, [Price] )` |
| MA 50 P |  | `IF ( [In Period] = 1, [MA 50] )` |
| MA 200 P |  | `IF ( [In Period] = 1, [MA 200] )` |
| Volume P |  | `IF ( [In Period] = 1, [Volume USD] )` |
| Gap to 200D P |  | `IF ( [In Period] = 1, [Gap to 200D] )` |
| Period First Close |  | `CALCULATE ( VAR s = [Latest Date] - [Period Days] VAR f = CALCULATE ( MIN ( Daily[date] ), ALL ( Dates ), Daily[date] > s ) RETURN CALCULATE ( MAX ( Daily[close] ), ALL ( Dates ), Daily[date] = f ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Period Return | Return from the start of the period to the latest close. | `DIVIDE ( [Latest Close], [Period First Close] ) - 1` |
| Period High |  | `CALCULATE ( VAR s = [Latest Date] - [Period Days] RETURN CALCULATE ( MAX ( Daily[high] ), ALL ( Dates ), Daily[date] > s ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Period Low |  | `CALCULATE ( VAR s = [Latest Date] - [Period Days] RETURN CALCULATE ( MIN ( Daily[low] ), ALL ( Dates ), Daily[date] > s ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Period Range | Average daily high-low range as a share of the open. | `CALCULATE ( VAR s = [Latest Date] - [Period Days] RETURN CALCULATE ( AVERAGE ( Daily[range_pct] ), ALL ( Dates ), Daily[date] > s ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Period Above 200D |  | `CALCULATE ( VAR s = [Latest Date] - [Period Days] RETURN CALCULATE ( DIVIDE ( SUM ( Daily[above_ma200] ), COUNT ( Daily[above_ma200] ) ), ALL ( Dates ), Daily[date] > s ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Period Vol | Annualised volatility of daily returns in the period. | `CALCULATE ( VAR s = [Latest Date] - [Period Days] RETURN CALCULATE ( STDEV.S ( Daily[return] ) * SQRT ( 365 ), ALL ( Dates ), Daily[date] > s ), TREATAS ( { [Sel Series] }, Series[series] ) )` |

## Returns

| Measure | What it shows | DAX |
|---|---|---|
| Avg Daily Return |  | `CALCULATE ( AVERAGE ( Daily[return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Median Daily Return |  | `CALCULATE ( MEDIAN ( Daily[return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Positive Days |  | `CALCULATE ( DIVIDE ( CALCULATE ( COUNTROWS ( Daily ), Daily[return] > 0 ), CALCULATE ( COUNT ( Daily[return] ) ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Best Day |  | `CALCULATE ( MAX ( Daily[return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Worst Day |  | `CALCULATE ( MIN ( Daily[return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Best Day Date |  | `CALCULATE ( VAR b = MAX ( Daily[return] ) RETURN CALCULATE ( MIN ( Daily[date] ), Daily[return] = b ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Worst Day Date |  | `CALCULATE ( VAR w = MIN ( Daily[return] ) RETURN CALCULATE ( MIN ( Daily[date] ), Daily[return] = w ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Annual Volatility | Standard deviation of daily returns × √365. | `CALCULATE ( STDEV.S ( Daily[return] ) * SQRT ( 365 ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| VaR 95 | Historical 95% one-day Value at Risk: 5% of days were this bad or worse. | `CALCULATE ( PERCENTILEX.INC ( FILTER ( Daily, NOT ISBLANK ( Daily[return] ) ), Daily[return], 0.05 ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| CVaR 95 | Average return on the worst 5% of days. | `CALCULATE ( VAR v = PERCENTILEX.INC ( FILTER ( Daily, NOT ISBLANK ( Daily[return] ) ), Daily[return], 0.05 ) RETURN AVERAGEX ( FILTER ( Daily, Daily[return] <= v ), Daily[return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Days in Bin | Days whose return falls in each 1-point bucket. | `CALCULATE ( COUNTROWS ( Daily ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Bin Colour |  | `IF ( MAX ( Daily[return_bin] ) < 0, "#EF4444", "#22C55E" )` |
| Month Return | Month-end to month-end close. | `CALCULATE ( AVERAGE ( Monthly[month_return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Year Return | Year-end to year-end close (first year from the first close). | `CALCULATE ( AVERAGE ( Yearly[year_return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Year Colour |  | `IF ( [Year Return] < 0, "#EF4444", "#22C55E" )` |
| Avg Abs Move | Average size of the daily move, up or down. | `CALCULATE ( AVERAGEX ( Daily, ABS ( Daily[return] ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |

## Risk and drawdowns

| Measure | What it shows | DAX |
|---|---|---|
| Drawdown | Close compared with the highest close so far. | `CALCULATE ( MIN ( Daily[drawdown] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Current Drawdown |  | `CALCULATE ( VAR d = CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ) RETURN CALCULATE ( MAX ( Daily[drawdown] ), ALL ( Dates ), Daily[date] = d ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Max Drawdown | Deepest fall from a previous high. | `CALCULATE ( CALCULATE ( MIN ( Daily[drawdown] ), ALL ( Dates ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Max Drawdown Date |  | `CALCULATE ( VAR m = CALCULATE ( MIN ( Daily[drawdown] ), ALL ( Dates ) ) RETURN CALCULATE ( MIN ( Daily[date] ), ALL ( Dates ), Daily[drawdown] = m ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Vol 30D | 30-day volatility of daily log returns, annualised. | `CALCULATE ( AVERAGE ( Daily[vol_30d] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Realized Vol | Volatility measured from 5-minute returns within each day, annualised. | `CALCULATE ( AVERAGE ( Daily[realized_vol] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Realized Vol 30D | 30-day average of daily realized volatility. | `CALCULATE ( AVERAGEX ( DATESINPERIOD ( Dates[Date], MAX ( Dates[Date] ), -30, DAY ), CALCULATE ( AVERAGE ( Daily[realized_vol] ) ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Latest Vol 30D |  | `CALCULATE ( VAR d = CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ) RETURN CALCULATE ( MAX ( Daily[vol_30d] ), ALL ( Dates ), Daily[date] = d ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Latest Vol 90D |  | `CALCULATE ( VAR d = CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ) RETURN CALCULATE ( MAX ( Daily[vol_90d] ), ALL ( Dates ), Daily[date] = d ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Latest Regime | Volatility regime on the last day: where 30-day volatility sits in the coin's own history. | `CALCULATE ( VAR d = CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ) ) RETURN CALCULATE ( MAX ( Daily[vol_regime] ), ALL ( Dates ), Daily[date] = d ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Regime Days |  | `CALCULATE ( COUNTROWS ( Daily ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Episode Depth |  | `CALCULATE ( MIN ( Episodes[depth] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Ep Trough |  | `CALCULATE ( MAX ( Episodes[trough_date] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Ep Days Down | Days from the high to the low. | `CALCULATE ( MAX ( Episodes[days_to_trough] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Ep Recovered |  | `CALCULATE ( IF ( ISBLANK ( MAX ( Episodes[recovery_date] ) ), "Not yet", FORMAT ( MAX ( Episodes[recovery_date] ), "dd mmm yyyy" ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Ep Days Back | Days from the low back to a new high. | `CALCULATE ( MAX ( Episodes[days_to_recover] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Ep Rank |  | `CALCULATE ( MAX ( Episodes[rank] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |

## Cycles and regimes

| Measure | What it shows | DAX |
|---|---|---|
| Cycle Index | Bitcoin close as an index: 100 on the halving day. | `AVERAGE ( Paths[index_100] )` |
| Days Since Halving |  | `DATEDIFF ( CALCULATE ( MAX ( Halvings[halving_date] ), ALL ( Halvings ) ), CALCULATE ( MAX ( Daily[date] ), ALL ( Dates ), Daily[series] = "BTC_BS" ), DAY )` |
| Avg Days to Peak | Average days from halving to cycle peak in cycles 2 and 3. | `CALCULATE ( AVERAGE ( Cycles[days_to_peak] ), Cycles[cycle] >= 2, Cycles[complete] = TRUE () )` |
| Current Cycle Multiple |  | `CALCULATE ( MAX ( Cycles[peak_multiple] ), Cycles[complete] = FALSE () )` |
| Current Cycle Fall |  | `CALCULATE ( MAX ( Cycles[fall_from_peak] ), Cycles[complete] = FALSE () )` |
| Regime Share |  | `CALCULATE ( DIVIDE ( SUM ( Regimes[days] ), CALCULATE ( SUM ( Regimes[days] ), ALL ( Regimes[vol_regime] ), ALL ( Regimes[Regime Order] ) ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Regime Mean Return |  | `CALCULATE ( AVERAGE ( Regimes[mean_return] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Regime Positive |  | `CALCULATE ( AVERAGE ( Regimes[positive_days] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Regime Worst |  | `CALCULATE ( MIN ( Regimes[worst_day] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Regime Spell | Average length of an unbroken run in the regime, in days. | `CALCULATE ( AVERAGE ( Regimes[avg_spell_days] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Regime Vol |  | `CALCULATE ( AVERAGE ( Regimes[avg_vol_30d] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Days Low |  | `CALCULATE ( CALCULATE ( COUNTROWS ( Daily ), Daily[vol_regime] = "Low" ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Days Normal |  | `CALCULATE ( CALCULATE ( COUNTROWS ( Daily ), Daily[vol_regime] = "Normal" ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Days High |  | `CALCULATE ( CALCULATE ( COUNTROWS ( Daily ), Daily[vol_regime] = "High" ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Days Extreme |  | `CALCULATE ( CALCULATE ( COUNTROWS ( Daily ), Daily[vol_regime] = "Extreme" ), TREATAS ( { [Sel Series] }, Series[series] ) )` |

## Five coins vs Bitcoin

| Measure | What it shows | DAX |
|---|---|---|
| Crash Move | Average move on days Bitcoin (Binance) fell 5% or more, common period. | `AVERAGE ( Crash[avg_on_crash_days] )` |
| Crash Fell More | Share of Bitcoin crash days on which the coin fell further than Bitcoin. | `AVERAGE ( Crash[fell_more_than_btc] )` |
| Corr Calm | Correlation with Bitcoin on days Bitcoin moved less than 2%. | `AVERAGE ( Crash[corr_calm_days] )` |
| Corr Big | Correlation with Bitcoin on days Bitcoin moved 5% or more. | `AVERAGE ( Crash[corr_big_move_days] )` |
| Down Beta | Move per 1% Bitcoin move on Bitcoin's down days. | `AVERAGE ( Crash[down_beta] )` |
| Up Beta | Move per 1% Bitcoin move on Bitcoin's up days. | `AVERAGE ( Crash[up_beta] )` |
| Crash Count |  | `CALCULATE ( MAX ( Crash[crash_days] ), Crash[series] = "BTC" )` |
| BTC Crash Move |  | `CALCULATE ( MAX ( Crash[avg_on_crash_days] ), Crash[series] = "BTC" )` |
| Alt Crash Move |  | `CALCULATE ( AVERAGE ( Crash[avg_on_crash_days] ), Crash[series] <> "BTC" )` |
| Alt Fell More |  | `CALCULATE ( AVERAGE ( Crash[fell_more_than_btc] ), Crash[series] <> "BTC" )` |
| Alt Corr Calm |  | `CALCULATE ( AVERAGE ( Crash[corr_calm_days] ), Crash[series] <> "BTC" )` |
| Alt Corr Big |  | `CALCULATE ( AVERAGE ( Crash[corr_big_move_days] ), Crash[series] <> "BTC" )` |
| Crash Colour |  | `IF ( SELECTEDVALUE ( Crash[series] ) = "BTC", "#F7931A", "#64748B" )` |
| Basket Value | Value of 100 invested on the first common day, rebalanced monthly. | `AVERAGE ( Baskets[value] )` |
| Basket Drawdown | Basket value compared with its highest value so far. | `AVERAGE ( Baskets[drawdown] )` |
| Basket Vol |  | `AVERAGE ( BasketSummary[volatility] )` |
| Basket Max DD |  | `AVERAGE ( BasketSummary[max_drawdown] )` |
| Basket Worst |  | `AVERAGE ( BasketSummary[worst_day] )` |
| Basket Crash |  | `AVERAGE ( BasketSummary[avg_on_btc_crash_days] )` |
| Basket CAGR |  | `AVERAGE ( BasketSummary[cagr] )` |
| Basket VaR |  | `AVERAGE ( BasketSummary[var_95] )` |
| Five Coin Vol |  | `CALCULATE ( [Basket Vol], BasketSummary[portfolio] = "Equal-weight 5 coins" )` |
| BTC Only Vol |  | `CALCULATE ( [Basket Vol], BasketSummary[portfolio] = "Bitcoin only" )` |
| Five Coin Worst |  | `CALCULATE ( [Basket Worst], BasketSummary[portfolio] = "Equal-weight 5 coins" )` |
| BTC Only Worst |  | `CALCULATE ( [Basket Worst], BasketSummary[portfolio] = "Bitcoin only" )` |
| Corr 90D | 90-day correlation of daily returns with Bitcoin (Binance). | `AVERAGE ( Daily[corr_btc_90d] )` |

## Intraday and USDT

| Measure | What it shows | DAX |
|---|---|---|
| Hourly Move | Average size of the hourly move (absolute log return). | `CALCULATE ( DIVIDE ( SUMX ( Hours, Hours[mean_abs_return] * Hours[hours] ), SUM ( Hours[hours] ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Busiest Hour |  | `CALCULATE ( VAR t = ADDCOLUMNS ( VALUES ( Hours[hour_utc] ), "m", [Hourly Move] ) RETURN MAXX ( TOPN ( 1, t, [m], DESC ), Hours[hour_utc] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Quietest Hour |  | `CALCULATE ( VAR t = ADDCOLUMNS ( VALUES ( Hours[hour_utc] ), "m", [Hourly Move] ) RETURN MAXX ( TOPN ( 1, t, [m], ASC ), Hours[hour_utc] ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Busiest vs Quietest |  | `CALCULATE ( VAR t = ADDCOLUMNS ( VALUES ( Hours[hour_utc] ), "m", [Hourly Move] ) RETURN DIVIDE ( MAXX ( t, [m] ), MINX ( t, [m] ) ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Weekend vs Weekday | Size of weekend hourly moves compared with weekdays. | `CALCULATE ( DIVIDE ( CALCULATE ( [Hourly Move], Hours[is_weekend] = TRUE () ), CALCULATE ( [Hourly Move], Hours[is_weekend] = FALSE () ) ) - 1, TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Hour Colour |  | `CALCULATE ( IF ( SELECTEDVALUE ( Hours[hour_utc] ) >= 13 && SELECTEDVALUE ( Hours[hour_utc] ) <= 15, "#F7931A", "#475569" ), TREATAS ( { [Sel Series] }, Series[series] ) )` |
| Peg Close bp | USDT/USD daily close, basis points from $1. | `AVERAGE ( Peg[deviation_bp] )` |
| Peg Low bp |  | `MIN ( Peg[low_bp] )` |
| Peg High bp |  | `MAX ( Peg[high_bp] )` |
| Peg Within 10bp | Share of days USDT closed within 0.1% of $1. | `DIVIDE ( CALCULATE ( COUNTROWS ( Peg ), ABS ( Peg[deviation_bp] ) <= 10 ), COUNTROWS ( Peg ) )` |
| Peg Largest bp |  | `MAX ( Peg[max_abs_bp] )` |
| Peg Largest Date |  | `VAR m = MAX ( Peg[max_abs_bp] ) RETURN CALCULATE ( MIN ( Peg[date] ), Peg[max_abs_bp] = m )` |

## Data quality

| Measure | What it shows | DAX |
|---|---|---|
| Zero Volume Share | Minutes with no trades (flat candles with zero volume). | `DIVIDE ( SUM ( Quality[zero_volume] ), SUM ( Quality[minutes] ) )` |
| Minutes |  | `SUM ( Quality[minutes] )` |
| Missing Minutes | Minutes with no candle at all (exchange down or not published). | `SUM ( Quality[missing_minutes] )` |
| Outage Minutes | Minutes inside published Bitstamp outages and maintenance. | `SUM ( Quality[outage_minutes] )` |
| Off Minute Fixed | Binance candles stamped seconds off the minute and snapped to it. | `SUM ( Quality[off_minute_rows_fixed] )` |
| Total Minutes |  | `CALCULATE ( SUM ( Quality[minutes] ), ALL ( Quality ) )` |
