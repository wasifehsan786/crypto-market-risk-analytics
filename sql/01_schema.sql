-- Crypto market warehouse on PostgreSQL + TimescaleDB
-- One minute-candle hypertable for all six series, plus the published daily table for checks.

CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE SCHEMA IF NOT EXISTS market;
CREATE SCHEMA IF NOT EXISTS mart;

-- Series: BTC_BS (Bitstamp BTC/USD since 2012) and BTC, ETH, BNB, XRP, SOL (Binance, priced in USDT)
CREATE TABLE market.series (
    series      text PRIMARY KEY,
    asset       text NOT NULL,
    name        text NOT NULL,
    source      text NOT NULL,
    quote       text NOT NULL,
    role        text NOT NULL
);

CREATE TABLE market.candle_1m (
    series      text        NOT NULL REFERENCES market.series,
    ts          timestamptz NOT NULL,
    open        double precision NOT NULL CHECK (open > 0),
    high        double precision NOT NULL,
    low         double precision NOT NULL CHECK (low > 0),
    close       double precision NOT NULL CHECK (close > 0),
    volume_usd  double precision NOT NULL CHECK (volume_usd >= 0),
    CHECK (high >= greatest(open, close, low) AND low <= least(open, close)),
    PRIMARY KEY (series, ts)
);

-- Hypertable: rows are stored in 30-day chunks by time
SELECT create_hypertable('market.candle_1m', by_range('ts', INTERVAL '30 days'));

CREATE TABLE market.halving (
    cycle        int PRIMARY KEY,
    halving_date date NOT NULL,
    block_height int  NOT NULL,
    reward_btc   numeric NOT NULL
);

-- Daily table published by the Python pipeline (data/marts/fact_daily.csv.gz); SQL results are checked against it
CREATE TABLE mart.fact_daily (
    series      text NOT NULL,
    date        date NOT NULL,
    open        double precision,
    high        double precision,
    low         double precision,
    close       double precision,
    volume_usd  double precision,
    minutes     int,
    return      double precision,
    drawdown    double precision,
    vol_30d     double precision,
    vol_regime  text,
    PRIMARY KEY (series, date)
);

-- Drawdown episodes published by Python (data/marts/drawdown_episodes.csv), checked against market.v_drawdown_episodes
CREATE TABLE mart.drawdown_episodes (
    series        text NOT NULL,
    peak_date     date NOT NULL,
    trough_date   date NOT NULL,
    recovery_date date,
    depth         double precision NOT NULL,
    PRIMARY KEY (series, peak_date)
);
