"""Wick quality indicator — detects long wicks at key levels as entry buff."""
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import calc_atr


def score_wick_quality(ohlcv_data, direction, sr_result=None):
    """Score wick quality at/near key S/R zones (0-8, B-tier x1.0).
    
    Detects long lower (support) or upper (resistance) wicks
    that indicate price rejection at key levels — a high-quality
    entry confirmation signal.
    """
    df_1h = ohlcv_data.get("1h")
    df_15m = ohlcv_data.get("15m")
    
    if df_1h is None or len(df_1h) < 20:
        return 0, "insufficient 1H data"
    
    # Compute bar properties for 1H
    total_range = df_1h["high"] - df_1h["low"]
    total_range = total_range.replace(0, np.nan)
    
    if direction == "long":
        lower_wick = df_1h["low"].combine(df_1h[["open", "close"]].min(axis=1),
                                          lambda lo, ref: ref - lo)
        wick_ratio = lower_wick / total_range
    else:
        upper_wick = df_1h[["open", "close"]].max(axis=1).combine(df_1h["high"],
                                          lambda ref, hi: hi - ref)
        wick_ratio = upper_wick / total_range
    
    wick_ratio = wick_ratio.fillna(0)
    
    # Check last 3 bars for significant wicks (>= 60% of range)
    recent_wicks = wick_ratio.iloc[-3:]
    significant = recent_wicks[recent_wicks >= 0.6]
    
    if len(significant) == 0:
        # Also check 15m for micro-timing wicks
        if df_15m is not None and len(df_15m) >= 10:
            range_15m = df_15m["high"] - df_15m["low"]
            range_15m = range_15m.replace(0, np.nan)
            
            if direction == "long":
                lower_w15 = df_15m["low"].combine(df_15m[["open", "close"]].min(axis=1),
                                                   lambda lo, ref: ref - lo)
                wick_ratio_15 = (lower_w15 / range_15m).fillna(0)
            else:
                upper_w15 = df_15m[["open", "close"]].max(axis=1).combine(df_15m["high"],
                                                   lambda ref, hi: hi - ref)
                wick_ratio_15 = (upper_w15 / range_15m).fillna(0)
            
            recent_15 = wick_ratio_15.iloc[-5:]
            sig_15 = recent_15[recent_15 >= 0.6]
            
            if len(sig_15) > 0:
                return 3, f"15m long {'lower' if direction == 'long' else 'upper'} wick {sig_15.iloc[-1]:.0%}, entry signal"
        
        return 1, "no significant wick in recent 3 1H bars"
    
    best_wick = significant.iloc[-1]
    
    # Bonus: wick at S/R zone
    zone_bonus = 0
    if sr_result:
        zone = sr_result.get("nearest_support") if direction == "long" else sr_result.get("nearest_resistance")
        if zone is not None:
            last_low = float(df_1h["low"].iloc[-1])
            if direction == "long" and abs(last_low - zone.lower) / max(zone.atr_val, 0.0001) <= 1.0:
                zone_bonus = 3
            elif direction == "short":
                last_high = float(df_1h["high"].iloc[-1])
                if abs(last_high - zone.upper) / max(zone.atr_val, 0.0001) <= 1.0:
                    zone_bonus = 3
    
    # Score based on wick strength and count
    if len(significant) >= 2:
        base = 5
        desc = f"consecutive {len(significant)} long {'lower' if direction == 'long' else 'upper'} wicks"
    else:
        base = 4
        desc = f"long {'lower' if direction == 'long' else 'upper'} wick {best_wick:.0%}"
    
    total = min(8, base + zone_bonus)
    if zone_bonus > 0:
        desc += ", at S/R zone"
    
    return total, desc
