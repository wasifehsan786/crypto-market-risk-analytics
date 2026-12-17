"""Paths, assets and fixed reference data used across the project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"                      # downloads, not committed
PROCESSED = DATA / "processed"          # minute Parquet, not committed
MARTS = DATA / "marts"                  # small tables, committed and read by Power BI
DOCS = ROOT / "docs"
IMAGES = ROOT / "images"

BITSTAMP_REPO = "https://github.com/ff137/bitstamp-btcusd-minute-data.git"
BINANCE_BASE = "https://data.binance.vision/data/spot"
BITSTAMP_API = "https://www.bitstamp.net/api/v2/ohlc"

# Five coins, one role each. All are priced in USDT on Binance so they can be compared
# like for like; Bitcoin also has a Bitstamp USD series that goes back to 2012.
ASSETS = {
    "BTC": {"name": "Bitcoin", "role": "Benchmark / store of value", "symbol": "BTCUSDT", "color": "#F7931A"},
    "ETH": {"name": "Ethereum", "role": "Smart-contract platform", "symbol": "ETHUSDT", "color": "#627EEA"},
    "BNB": {"name": "BNB", "role": "Exchange token", "symbol": "BNBUSDT", "color": "#F0B90B"},
    "XRP": {"name": "XRP", "role": "Payments", "symbol": "XRPUSDT", "color": "#00AAE4"},
    "SOL": {"name": "Solana", "role": "High-throughput platform", "symbol": "SOLUSDT", "color": "#DC1FFF"},
}
BINANCE_FIRST_MONTH = "2017-08"         # first month Binance published spot candles

# Bitcoin block-reward halvings (UTC date of the halving block)
HALVINGS = [
    ("2012-11-28", 210_000, 25.0),
    ("2016-07-09", 420_000, 12.5),
    ("2020-05-11", 630_000, 6.25),
    ("2024-04-20", 840_000, 3.125),
]

# Trading sessions by UTC hour (a simple, documented approximation)
SESSIONS = {"Asia": range(0, 8), "Europe": range(8, 14), "US": range(14, 22), "Late US": range(22, 24)}

DAYS_PER_YEAR = 365                     # crypto trades every day
COMPLETE_DAY_SHARE = 0.95               # a day needs 95% of its minutes to count as complete
