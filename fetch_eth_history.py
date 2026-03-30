"""
Fetch ETH/USDT historical OHLCV data for the ETH backtest.

Fetches:
  - 180 days of 15m candles → data/ETHUSDT_15m_last_180d.csv
  - 200 days of 1h  candles → data/ETHUSDT_1h_last_200d.csv

Usage:
    python3 fetch_eth_history.py
"""

import sys
import os

# Reuse fetch logic from fetch_history
sys.path.insert(0, os.path.dirname(__file__))

from fetch_history import fetch_candles, save_csv
from exchange import create_exchange

SYMBOL     = "ETH/USDT"
SYMBOL_RAW = "ETHUSDT"
OUTPUT_DIR = "data"

DAYS_15M = 180
DAYS_1H  = 200


if __name__ == "__main__":
    exchange = create_exchange()

    rows_15m = fetch_candles(exchange, SYMBOL, "15m", DAYS_15M)
    save_csv(rows_15m, f"{OUTPUT_DIR}/{SYMBOL_RAW}_15m_last_{DAYS_15M}d.csv")

    rows_1h = fetch_candles(exchange, SYMBOL, "1h", DAYS_1H)
    save_csv(rows_1h, f"{OUTPUT_DIR}/{SYMBOL_RAW}_1h_last_{DAYS_1H}d.csv")

    print("\n[fetch] ETH/USDT data fetched successfully.")
