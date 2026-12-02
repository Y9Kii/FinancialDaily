# Test final proposed thresholds against actual data
import sys; sys.path.insert(0, '.')
import numpy as np
from backend.fetcher.multi_crypto import fetch_all_data, get_dynamic_symbol_map
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP
from backend.modules.opportunities.indicators import atr_percentile, calc_rsi

symbol_map = get_dynamic_symbol_map()
crypto_data = fetch_all_data(list(symbol_map.keys()), ["1d", "4h", "1h"])
stock_data = fs(list(STOCK_SWAP_MAP.keys()), ["1d", "4h", "1h"])
all_data = {**crypto_data, **stock_data}

# Final proposed thresholds
proposed = {
    "extreme_low":  (40, 60),
    "low":          (38, 62),
    "normal":       (35, 65),
    "high":         (30, 70),
    "extreme_high": (25, 75),
}

vol_tiers = [(0,0.15,"EL"), (0.15,0.30,"LO"), (0.30,0.70,"NO"), (0.70,0.85,"HI"), (0.85,1.01,"EH")]
tier_names = {"EL":"extreme_low","LO":"low","NO":"normal","HI":"high","EH":"extreme_high"}

results = []
for sym, dfs in all_data.items():
    for tf in ["4h", "1h"]:
        df = dfs.get(tf)
        if df is None or len(df) < 120: continue
        try:
            pct = atr_percentile(df["high"], df["low"], df["close"], lookback=100)
            rsi = float(calc_rsi(df).iloc[-1])
            if np.isnan(pct) or np.isnan(rsi): continue
            vol = "NO"
            for lo, hi, lbl in vol_tiers:
                if lo <= pct < hi: vol = lbl; break
            pl, ps = proposed[tier_names[vol]]
            results.append({"vol":vol, "rsi":rsi, "tf":tf, "L": rsi<pl, "S": rsi>ps})
        except: pass

n = len(results)
pL = sum(1 for r in results if r["L"])
pS = sum(1 for r in results if r["S"])

print(f"Total: {n} obs")
print(f"Overall trigger: Long={pL}({pL/n*100:.1f}%) Short={pS}({pS/n*100:.1f}%)")
print()

for lo, hi, lbl in vol_tiers:
    td = [r for r in results if r["vol"] == lbl]
    if not td: continue
    m = len(td)
    rsis = [r["rsi"] for r in td]
    pl, ps = proposed[tier_names[lbl]]
    L = sum(1 for r in td if r["L"])
    S = sum(1 for r in td if r["S"])
    rng = f"{min(rsis):.0f}-{max(rsis):.0f}"
    print(f"  {lbl}(n={m:2d}) RSI={rng:>7s}  L<{pl}:{L}/{m}={L/m*100:.0f}%  S>{ps}:{S}/{m}={S/m*100:.0f}%")

print(f"\nDesign target: 5-15% in low vol, 1-5% in high vol")
print(f"Should be monotonically: low vol > normal vol > high vol triggers")
