-- Checks: the build fails if SQL and Python disagree or the aggregates lose minutes.

DO $$
DECLARE n bigint; m bigint;
BEGIN
    -- 1. Every minute is counted once in the hourly and daily aggregates
    SELECT count(*) INTO n FROM market.candle_1m;
    SELECT sum(minutes) INTO m FROM market.candle_1d;
    IF n <> m THEN RAISE EXCEPTION 'daily aggregate holds % minutes, table has %', m, n; END IF;
    SELECT sum(minutes) INTO m FROM market.candle_1h;
    IF n <> m THEN RAISE EXCEPTION 'hourly aggregate holds % minutes, table has %', m, n; END IF;

    -- 2. Same complete days in SQL and in the published daily table
    SELECT count(*) INTO n FROM market.v_daily v
        FULL JOIN mart.fact_daily f USING (series, date)
        WHERE v.series IS NULL OR f.series IS NULL;
    IF n > 0 THEN RAISE EXCEPTION '% days differ between SQL and the published daily table', n; END IF;

    -- 3. Same OHLC, volume, return and drawdown
    SELECT count(*) INTO n FROM market.v_daily v JOIN mart.fact_daily f USING (series, date)
        WHERE abs(v.open - f.open) > 1e-9 * f.open OR abs(v.high - f.high) > 1e-9 * f.high
           OR abs(v.low - f.low) > 1e-9 * f.low OR abs(v.close - f.close) > 1e-9 * f.close
           OR v.minutes <> f.minutes
           OR abs(v.volume_usd - f.volume_usd) > 1e-6 * greatest(f.volume_usd, 1)
           OR abs(coalesce(v.return, 0) - coalesce(f.return, 0)) > 1e-9
           OR abs(v.drawdown - f.drawdown) > 1e-9;
    IF n > 0 THEN RAISE EXCEPTION '% days have different values in SQL and Python', n; END IF;

    -- 4. Same volatility regime label on every day
    SELECT count(*) INTO n FROM market.v_vol_regime v JOIN mart.fact_daily f USING (series, date)
        WHERE v.vol_regime IS DISTINCT FROM f.vol_regime;
    IF n > 0 THEN RAISE EXCEPTION '% days have a different volatility regime', n; END IF;

    -- 5. Same drawdown episodes (peak, trough, recovery, depth) in SQL and Python
    SELECT count(*) INTO n FROM market.v_drawdown_episodes v
        FULL JOIN mart.drawdown_episodes p USING (series, peak_date)
        WHERE v.series IS NULL OR p.series IS NULL OR v.trough_date <> p.trough_date
           OR v.recovery_date IS DISTINCT FROM p.recovery_date OR abs(v.depth - p.depth) > 1e-9;
    IF n > 0 THEN RAISE EXCEPTION '% drawdown episodes differ between SQL and Python', n; END IF;

    -- 6. Minute chunks older than 30 days are compressed
    SELECT count(*) INTO n FROM timescaledb_information.chunks
        WHERE hypertable_name = 'candle_1m' AND NOT is_compressed AND range_end < now() - INTERVAL '31 days';
    IF n > 0 THEN RAISE EXCEPTION '% old chunks are not compressed', n; END IF;

    RAISE NOTICE 'all warehouse checks passed';
END $$;
