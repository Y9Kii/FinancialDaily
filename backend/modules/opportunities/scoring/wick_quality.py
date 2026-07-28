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
    
    # Helper: check if a bar is a valid pin bar (hammer / shooting star)
    # Pin bar criteria: wick >= 60% range, body <= 30% range, close above/below midpoint
    def _is_pin_bar(open_p, high_p, low_p, close_p, dir_):
        tr = max(high_p - low_p, 0.0001)
        body = abs(close_p - open_p)
        if dir_ == "long":
            lower_wick = min(open_p, close_p) - low_p
            wick_ratio = lower_wick / tr
            body_ratio = body / tr
            midpoint = (high_p + low_p) / 2
            return wick_ratio >= 0.6 and body_ratio <= 0.3 and close_p > midpoint
        else:
            upper_wick = high_p - max(open_p, close_p)
            wick_ratio = upper_wick / tr
            body_ratio = body / tr
            midpoint = (high_p + low_p) / 2
            return wick_ratio >= 0.6 and body_ratio <= 0.3 and close_p < midpoint
    
    # Helper: compute wick ratio for a dataframe (for simple wick check)
    def _wick_ratio(df, dir_):
        tr = df["high"] - df["low"]
        tr = tr.replace(0, np.nan)
        if dir_ == "long":
            lw = df["low"].combine(df[["open", "close"]].min(axis=1), lambda lo, ref: ref - lo)
            return (lw / tr).fillna(0)
        else:
            uw = df[["open", "close"]].max(axis=1).combine(df["high"], lambda ref, hi: hi - ref)
            return (uw / tr).fillna(0)
    
    def _find_pin_bars(df, dir_):
        count = 0
        for i in range(len(df) - 5, len(df)):
            if _is_pin_bar(float(df["open"].iloc[i]), float(df["high"].iloc[i]),
                          float(df["low"].iloc[i]), float(df["close"].iloc[i]), dir_):
                count += 1
        return count
    
    def _find_any_wicks(df, dir_):
        wr = _wick_ratio(df, dir_)
        recent = wr.iloc[-5:]
        return recent[recent >= 0.6]
    
    # ---- Priority 1: 15m entry timeframe ----
    has_15m = df_15m is not None and len(df_15m) >= 10
    has_1h = df_1h is not None and len(df_1h) >= 20
    
    if not has_1h and not has_15m:
        return 0, "insufficient data"
    
    # Check 15m first for pin bars (highest quality signal)
    pin_15m = _find_pin_bars(df_15m, direction) if has_15m else 0
    any_15m = _find_any_wicks(df_15m, direction) if has_15m else pd.Series(dtype=float)
    
    # Check 1H for confirmation
    pin_1h = _find_pin_bars(df_1h, direction) if has_1h else 0
    any_1h = _find_any_wicks(df_1h, direction) if has_1h else pd.Series(dtype=float)
    
    # Scoring: pin bars > simple wicks
    # 15m pin bar = strongest entry signal
    if pin_15m >= 2:
        base = 6
        desc = f"15m {pin_15m}x pin bar(s)"
    elif pin_15m == 1:
        base = 5
        desc = f"15m 1x pin bar"
    elif len(any_15m) >= 2:
        base = 4
        desc = f"15m {len(any_15m)}x long wick"
    elif len(any_15m) == 1:
        base = 3
        desc = "15m single long wick"
    elif pin_1h >= 2:
        base = 5
        desc = f"1H {pin_1h}x pin bar(s)"
    elif pin_1h == 1:
        base = 4
        desc = f"1H 1x pin bar"
    elif len(any_1h) >= 2:
        base = 3
        desc = f"1H {len(any_1h)}x long wick"
    elif len(any_1h) == 1:
        base = 2
        desc = "1H single long wick"
    else:
        return 1, "no significant wick signal"
    
    # Bonus: wick at S/R zone
    zone_bonus = 0
    if sr_result:
        zone = sr_result.get("nearest_support") if direction == "long" else sr_result.get("nearest_resistance")
        if zone is not None:
            # Use 15m data for zone proximity check if available, else 1H
            check_df = df_15m if has_15m and len(df_15m) >= 3 else df_1h
            if direction == "long":
                last_low = float(check_df["low"].iloc[-1])
                if abs(last_low - zone.lower) / max(zone.atr_val, 0.0001) <= 1.0:
                    zone_bonus = 3
                elif abs(last_low - zone.lower) / max(zone.atr_val, 0.0001) <= 2.0:
                    zone_bonus = 1
            else:
                last_high = float(check_df["high"].iloc[-1])
                if abs(last_high - zone.upper) / max(zone.atr_val, 0.0001) <= 1.0:
                    zone_bonus = 3
                elif abs(last_high - zone.upper) / max(zone.atr_val, 0.0001) <= 2.0:
                    zone_bonus = 1
    
    total = min(8, base + zone_bonus)
    if zone_bonus > 0:
        desc += ", at S/R zone"
    
    return total, desc
