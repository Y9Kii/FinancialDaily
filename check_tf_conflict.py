import sys; sys.path.insert(0, '.')
import json, glob, pandas as pd, numpy as np

from backend.modules.opportunities.indicators import detect_market_state
from backend.fetcher.multi_crypto import fetch_all_data, get_dynamic_symbol_map
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP

print("Fetching data...")
symbol_map = get_dynamic_symbol_map()
crypto_data = fetch_all_data(list(symbol_map.keys()), ["1d", "4h"])
stock_data = fs(list(STOCK_SWAP_MAP.keys()), ["1d", "4h"])
all_data = {**crypto_data, **stock_data}

conflicts = []
for sym, dfs in all_data.items():
    df_1d = dfs.get("1d")
    df_4h = dfs.get("4h")
    if df_1d is None or df_4h is None or len(df_1d) < 100 or len(df_4h) < 100:
        continue
    try:
        s1 = detect_market_state(df_1d)
        s4 = detect_market_state(df_4h)
        q1 = s1["quadrant"]
        q4 = s4["quadrant"]
        if q1 != q4:
            conflicts.append({
                "symbol": sym,
                "q1d": q1,
                "q4h": q4,
                "d1d": s1["direction"],
                "d4h": s4["direction"],
                "adx1d": s1["adx_value"],
                "adx4h": s4["adx_value"],
                "vol1d": s1["volatility"],
                "vol4h": s4["volatility"],
                "conf1d": s1["confidence"],
                "conf4h": s4["confidence"],
            })
    except:
        pass

print(f"\nTotal symbols: {len(all_data)}, conflicts: {len(conflicts)}\n")

# Show interesting conflict types
for c in conflicts[:20]:
    print(f"  {c['symbol']:6s}  1d[{c['q1d']:25s}] adx={c['adx1d']:4.1f} vol={c['vol1d']:12s} dir={c['d1d']:6s} c={c['conf1d']}")
    print(f"         4h[{c['q4h']:25s}] adx={c['adx4h']:4.1f} vol={c['vol4h']:12s} dir={c['d4h']:6s} c={c['conf4h']}")
    print()
