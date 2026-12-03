"""Pre-fetch script: warm up all data caches without scoring.
Run at 20:00 and at system startup to keep caches hot for the 08:00 report.
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from backend.fetcher.multi_crypto import fetch_all_data as fc, fetch_current_prices, get_dynamic_symbol_map
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP

symbols = list(get_dynamic_symbol_map().keys())
stock_symbols = list(STOCK_SWAP_MAP.keys())
tfs = ["1h", "4h", "1d"]

print(f"[Prefetch] {len(symbols)} crypto + {len(stock_symbols)} stocks")
t0 = time.time()

# Crypto
fetch_current_prices(symbols)
fc(symbols, tfs)
print(f"  Crypto done in {time.time()-t0:.0f}s")

# Stocks
fs(stock_symbols, tfs)
print(f"  Total: {time.time()-t0:.0f}s")
print("[Prefetch] Complete - caches warmed")
