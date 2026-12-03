import sys; sys.path.insert(0, '.')
import pandas as pd, numpy as np
from backend.fetcher.multi_crypto import fetch_all_data, get_dynamic_symbol_map
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP
from backend.modules.opportunities.indicators import atr_percentile, calc_adx

print("Fetching all symbols...")
symbol_map = get_dynamic_symbol_map()
crypto_data = fetch_all_data(list(symbol_map.keys()), ["1d"])
stock_data = fs(list(STOCK_SWAP_MAP.keys()), ["1d"])
all_data = {**crypto_data, **stock_data}

atr_pcts = []
adx_vals = []
symbols = []

for sym, dfs in all_data.items():
    df = dfs.get("1d")
    if df is not None and len(df) >= 120:
        try:
            pct = atr_percentile(df["high"], df["low"], df["close"], lookback=100)
            adx = float(calc_adx(df).iloc[-1])
            if not np.isnan(pct) and not np.isnan(adx):
                atr_pcts.append(pct)
                adx_vals.append(adx)
                symbols.append(sym)
        except: pass

pcts = np.array(atr_pcts)
adx = np.array(adx_vals)

print(f"\nProcessed: {len(pcts)} symbols\n")
print(f"ATR percentile: mean={pcts.mean():.1%} median={np.median(pcts):.1%} std={pcts.std():.1%}")
print(f"Range: {pcts.min():.1%} - {pcts.max():.1%}")
print()

tiers = [
    ("极端低波 (<15%)", 0, 0.15),
    ("低波 (15-30%)", 0.15, 0.30),
    ("正常波 (30-70%)", 0.30, 0.70),
    ("高波 (70-85%)", 0.70, 0.85),
    ("极端高波 (>85%)", 0.85, 1.01),
]
for label, lo, hi in tiers:
    count = ((pcts >= lo) & (pcts < hi)).sum()
    pct_p = count / len(pcts) * 100
    bar = "=" * int(pct_p)
    print(f"  {label:22s}: {count:3d} ({pct_p:5.1f}%) {bar}")

# Show what ATR% values correspond to each tier
print("\n=== ATR% values at percentile boundaries ===")
for pct_boundary in [0.15, 0.30, 0.50, 0.70, 0.85]:
    # Find symbols near these boundaries
    pass

# RSI distribution by volatility tier
print("\n=== RSI range per tier (1d) ===")
from backend.modules.opportunities.indicators import calc_rsi
for label, lo, hi in tiers:
    rsi_vals = []
    for sym, dfs in all_data.items():
        df = dfs.get("1d")
        if df is not None and len(df) >= 120:
            try:
                pct = atr_percentile(df["high"], df["low"], df["close"], lookback=100)
                if lo <= pct < hi:
                    rsi = float(calc_rsi(df).iloc[-1])
                    if not np.isnan(rsi):
                        rsi_vals.append(rsi)
            except: pass
    if rsi_vals:
        r = np.array(rsi_vals)
        print(f"  {label:22s}: n={len(r):2d}  mean={r.mean():.1f}  std={r.std():.1f}  min={r.min():.0f}  max={r.max():.0f}")

print("\n=== ADX distribution ===")
adx_tiers_labels = [
    ("死 (<15)", 0, 15),
    ("过渡 (15-20)", 15, 20),
    ("弱 (20-25)", 20, 25),
    ("中 (25-30)", 25, 30),
    ("中强 (30-40)", 30, 40),
    ("强 (40-50)", 40, 50),
    ("极强 (>50)", 50, 200),
]
for label, lo, hi in adx_tiers_labels:
    count = ((adx >= lo) & (adx < hi)).sum()
    print(f"  {label:15s}: {count:2d} ({count/len(adx)*100:4.1f}%)")
