-- Continuous aggregates: minutes -> hours -> days, kept up to date by TimescaleDB.
-- OHLC uses first/last by time, never an average of prices.

CREATE MATERIALIZED VIEW market.candle_1h
WITH (timescaledb.continuous) AS
SELECT series,
       time_bucket(INTERVAL '1 hour', ts) AS hour,
       first(open, ts)  AS open,
       max(high)        AS high,
       min(low)         AS low,
       last(close, ts)  AS close,
       sum(volume_usd)  AS volume_usd,
       count(*)         AS minutes
FROM market.candle_1m
GROUP BY series, time_bucket(INTERVAL '1 hour', ts)
WITH NO DATA;

-- Built on the hourly aggregate (an aggregate of an aggregate)
CREATE MATERIALIZED VIEW market.candle_1d
WITH (timescaledb.continuous) AS
SELECT series,
       time_bucket(INTERVAL '1 day', hour) AS day,
       first(open, hour)  AS open,
       max(high)          AS high,
       min(low)           AS low,
       last(close, hour)  AS close,
       sum(volume_usd)    AS volume_usd,
       sum(minutes)       AS minutes
FROM market.candle_1h
GROUP BY series, time_bucket(INTERVAL '1 day', hour)
WITH NO DATA;

CALL refresh_continuous_aggregate('market.candle_1h', NULL, NULL);
CALL refresh_continuous_aggregate('market.candle_1d', NULL, NULL);

-- Keep both aggregates current as new minutes arrive
SELECT add_continuous_aggregate_policy('market.candle_1h',
       start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '1 hour');
SELECT add_continuous_aggregate_policy('market.candle_1d',
       start_offset => INTERVAL '7 days', end_offset => INTERVAL '1 day', schedule_interval => INTERVAL '1 day');

-- Columnar compression of minute chunks older than 30 days, segmented by series
ALTER TABLE market.candle_1m SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'series',
    timescaledb.compress_orderby   = 'ts'
);
SELECT add_compression_policy('market.candle_1m', compress_after => INTERVAL '30 days');
SELECT count(compress_chunk(c, if_not_compressed => true))
FROM show_chunks('market.candle_1m', older_than => INTERVAL '30 days') c;
