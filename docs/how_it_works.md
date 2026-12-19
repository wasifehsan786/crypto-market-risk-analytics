# How it works, in one page

A short walk-through of the parts an interviewer is most likely to ask about: the warehouse, one analysis view, and the checks that tie SQL to Python.

## 1. The warehouse (`sql/01_schema.sql`, `sql/02_aggregates.sql`)

- **One minute table for all six series.** `market.candle_1m` holds every one-minute candle, keyed by `(series, ts)`. Check constraints reject non-positive prices and candles whose high is below the open, close or low.
- **Hypertable.** `create_hypertable(... by_range('ts', INTERVAL '30 days'))` makes TimescaleDB store the table in 30-day chunks. A query for one month reads one or two chunks instead of the whole 30-million-row table.
- **Continuous aggregates.** `market.candle_1h` rolls minutes into hours and `market.candle_1d` rolls hours into days. Open is `first(open, ts)` and close is `last(close, ts)`, the price at the start and end of the bucket, never an average. Refresh policies keep both current as new minutes arrive.
- **Compression.** Chunks older than 30 days are stored column by column, segmented by series and ordered by time. Old data takes far less space, and queries on a single series stay fast.

## 2. One view, rebuilt by hand: drawdown episodes (`sql/03_analysis.sql`)

A drawdown episode runs from a price peak, through its trough, to the day the old peak is regained.

1. `market.v_daily` computes each day's drawdown: close ÷ highest close so far − 1. It is 0 on a new high.
2. A running count of the days where drawdown = 0 gives every day an **episode number**. The number only increases on a new high, so all the days between two highs share one number. This is the gaps-and-islands technique.
3. Grouping by episode gives the peak date (the first day), the depth (the lowest drawdown) and the trough date (the day that depth is reached).
4. The recovery date is the first day of the next episode, the next new high. An episode with no later high has no recovery yet.
5. Only falls of 20% or more are kept.

To rebuild it: write step 2 as a window function, `sum(case when drawdown = 0 then 1 else 0 end) over (partition by series order by date)`, then group by series and episode.

## 3. The checks that tie SQL to Python (`sql/04_checks.sql`)

The CI build stops if any of these fail:

1. Every minute appears exactly once in the hourly and daily aggregates (the minute counts add up).
2. SQL and the Python daily table contain the same complete days.
3. Open, high, low, close, volume, return and drawdown agree on every day, to 1e-9 relative tolerance.
4. Every day has the same volatility regime label in both.
5. Drawdown episodes (peak, trough, recovery, depth) are identical in both.

## 4. Likely interview questions

| Question | Answer |
|---|---|
| Why TimescaleDB instead of plain PostgreSQL? | 30 million minute rows grow every day. Chunking, continuous aggregates and compression keep hourly and daily queries fast without hand-written summary tables, and it is still PostgreSQL SQL. |
| Why first/last for open and close instead of an average? | A daily candle's open is the first trade of the day and its close is the last; an average would describe a price nobody traded at. |
| How do you know the SQL is right? | It is checked against an independent Python implementation on every push: same days, same values, same regimes, same drawdown episodes. |
| What is the main bias in the results? | Hindsight in the coin list: BNB and SOL are included because they are large today. The basket's higher return is labelled as hindsight, and the risk comparison is the finding that does not depend on it. |
| Why does a five-coin basket not reduce risk? | On Bitcoin's big down days, the other coins fall further and correlations rise to 0.71–0.91, so diversification disappears exactly when it is needed. |
