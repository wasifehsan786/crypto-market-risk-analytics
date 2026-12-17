-- Analysis views on top of the daily and hourly aggregates.

-- Complete days only: the first day of a series and today are dropped when partial
CREATE VIEW market.v_daily AS
WITH d AS (
    SELECT c.*,
           row_number() OVER (PARTITION BY series ORDER BY day)      AS rn_first,
           row_number() OVER (PARTITION BY series ORDER BY day DESC) AS rn_last
    FROM market.candle_1d c
    WHERE day < date_trunc('day', now() AT TIME ZONE 'UTC')
)
SELECT series, day::date AS date, open, high, low, close, volume_usd, minutes,
       close / lag(close) OVER w - 1                                  AS return,
       ln(close / lag(close) OVER w)                                   AS log_return,
       max(close) OVER (w ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ath,
       close / max(close) OVER (w ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) - 1 AS drawdown
FROM d
WHERE NOT (rn_first = 1 AND minutes < 1440)
  AND NOT (rn_last = 1 AND minutes < 0.95 * 1440)
WINDOW w AS (PARTITION BY series ORDER BY day);

-- 30-day annualised volatility from daily log returns
CREATE VIEW market.v_volatility AS
SELECT series, date, close, log_return,
       CASE WHEN count(log_return) OVER w30 = 30
            THEN stddev_samp(log_return) OVER w30 * sqrt(365) END AS vol_30d
FROM market.v_daily
WINDOW w30 AS (PARTITION BY series ORDER BY date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW);

-- Volatility regime: position of today's 30-day volatility in the series' own history
CREATE VIEW market.v_vol_regime AS
WITH t AS (
    SELECT series,
           percentile_cont(0.25) WITHIN GROUP (ORDER BY vol_30d) AS p25,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY vol_30d) AS p75,
           percentile_cont(0.95) WITHIN GROUP (ORDER BY vol_30d) AS p95
    FROM market.v_volatility WHERE vol_30d IS NOT NULL GROUP BY series
)
SELECT v.series, v.date, v.vol_30d,
       CASE WHEN v.vol_30d IS NULL THEN NULL
            WHEN v.vol_30d <= t.p25 THEN 'Low'
            WHEN v.vol_30d <= t.p75 THEN 'Normal'
            WHEN v.vol_30d <= t.p95 THEN 'High'
            ELSE 'Extreme' END AS vol_regime
FROM market.v_volatility v JOIN t USING (series);

-- Month-end to month-end returns
CREATE VIEW market.v_monthly_returns AS
WITH m AS (
    SELECT DISTINCT ON (series, date_trunc('month', date))
           series, date_trunc('month', date)::date AS month, close
    FROM market.v_daily
    ORDER BY series, date_trunc('month', date), date DESC
)
SELECT series, month, close AS month_end_close,
       close / lag(close) OVER (PARTITION BY series ORDER BY month) - 1 AS monthly_return
FROM m;

-- Ten best and ten worst days per series
CREATE VIEW market.v_extreme_days AS
SELECT * FROM (
    SELECT series, date, return,
           rank() OVER (PARTITION BY series ORDER BY return DESC) AS best_rank,
           rank() OVER (PARTITION BY series ORDER BY return ASC)  AS worst_rank
    FROM market.v_daily WHERE return IS NOT NULL
) r
WHERE best_rank <= 10 OR worst_rank <= 10;

-- Drawdown episodes (gaps and islands): each run of days below the previous all-time high
CREATE VIEW market.v_drawdown_episodes AS
WITH flagged AS (
    SELECT series, date, close, drawdown,
           sum(CASE WHEN drawdown = 0 THEN 1 ELSE 0 END)
               OVER (PARTITION BY series ORDER BY date) AS episode
    FROM market.v_daily
), ep AS (
    SELECT series, episode,
           min(date) AS peak_date,
           min(drawdown) AS depth,
           max(date) FILTER (WHERE drawdown < 0) AS last_day_below
    FROM flagged GROUP BY series, episode
), trough AS (
    SELECT DISTINCT ON (f.series, f.episode) f.series, f.episode, f.date AS trough_date
    FROM flagged f JOIN ep USING (series, episode)
    WHERE f.drawdown = ep.depth
    ORDER BY f.series, f.episode, f.date
)
SELECT e.series, e.peak_date, t.trough_date, e.depth,
       (SELECT min(date) FROM flagged n WHERE n.series = e.series AND n.episode = e.episode + 1) AS recovery_date,
       t.trough_date - e.peak_date AS days_to_trough
FROM ep e JOIN trough t USING (series, episode)
WHERE e.depth <= -0.20;

-- Bitcoin crash days (Binance BTC down 5% or more) and what the other coins did the same day
CREATE VIEW market.v_btc_crash_days AS
SELECT b.date, b.return AS btc_return, o.series, o.return AS coin_return,
       o.return < b.return AS fell_more_than_btc
FROM market.v_daily b
JOIN market.v_daily o ON o.date = b.date AND o.series NOT IN ('BTC', 'BTC_BS')
WHERE b.series = 'BTC' AND b.return <= -0.05;

-- Hour-of-day profile: average size of hourly moves, by series, year and UTC hour
CREATE VIEW market.v_hour_of_day AS
WITH h AS (
    SELECT series, hour, volume_usd,
           ln(close / lag(close) OVER (PARTITION BY series ORDER BY hour)) AS log_return,
           hour - lag(hour) OVER (PARTITION BY series ORDER BY hour)       AS gap
    FROM market.candle_1h WHERE minutes >= 57
)
SELECT series, extract(year FROM hour)::int AS year, extract(hour FROM hour)::int AS hour_utc,
       count(*) AS hours, avg(abs(log_return)) AS mean_abs_return, sum(volume_usd) AS volume_usd
FROM h WHERE gap = INTERVAL '1 hour'
GROUP BY 1, 2, 3;

-- Bitcoin price indexed to 100 on each halving day (Bitstamp series, back to 2012)
CREATE VIEW market.v_halving_cycles AS
SELECT h.cycle, h.halving_date, d.date, d.date - h.halving_date AS days_since_halving,
       100 * d.close / first_value(d.close) OVER (PARTITION BY h.cycle ORDER BY d.date) AS index_100
FROM market.halving h
JOIN market.v_daily d ON d.series = 'BTC_BS'
 AND d.date >= h.halving_date AND d.date < h.halving_date + 1460;
