"""EMA bounce confirmation — detects price respect of EMA21/55 on entry timeframe."""
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import calc_ema


def score_ema_bounce(ohlcv_data, direction, entry_price):
    """Score EMA bounce quality on entry timeframes (0-8, B-tier x1.0).
    
    Checks whether price has bounced off EMA21 or EMA55 as support (long)
    or resistance (short) in recent bars. The bounce pattern confirms the
    EMA as a validated level that the market respects.
    """
    df_1h = ohlcv_data.get("1h")
    df_15m = ohlcv_data.get("15m")
    
    if df_1h is None or len(df_1h) < 55:
        return 0, "insufficient 1H data for EMA calculation"
    
    score = 0
    reasons = []
    
    # Check 1H EMA bounces
    for period, label, max_bonus in [(21, "EMA21", 4), (55, "EMA55", 3)]:
        if len(df_1h) < period + 5:
            continue
        ema_vals = calc_ema(df_1h, period)
        
        # Look at last 10 bars for EMA touch-and-bounce patterns
        touches = 0
        for i in range(max(0, len(df_1h) - 10), len(df_1h) - 1):
            bar_low = float(df_1h["low"].iloc[i])
            bar_high = float(df_1h["high"].iloc[i])
            bar_close = float(df_1h["close"].iloc[i])
            ema = float(ema_vals.iloc[i])
            
            if direction == "long":
                # Support: low touches EMA then close above it
                if bar_low <= ema * 1.003 and bar_close > ema:
                    touches += 1
            else:
                # Resistance: high touches EMA then close below it
                if bar_high >= ema * 0.997 and bar_close < ema:
                    touches += 1
        
        if touches >= 2:
            score += max_bonus
            reasons.append(f"1H {label} touched {touches}x then bounced")
        elif touches == 1:
            score += max_bonus // 2
            reasons.append(f"1H {label} touched 1x")
    
    # Check 15m EMA bounces for micro-timing bonus
    if df_15m is not None and len(df_15m) >= 55:
        ema21_15 = calc_ema(df_15m, 21)
        touches_15 = 0
        for i in range(max(0, len(df_15m) - 15), len(df_15m) - 1):
            bar_low = float(df_15m["low"].iloc[i])
            bar_high = float(df_15m["high"].iloc[i])
            bar_close = float(df_15m["close"].iloc[i])
            ema = float(ema21_15.iloc[i])
            
            if direction == "long":
                if bar_low <= ema * 1.002 and bar_close > ema:
                    touches_15 += 1
            else:
                if bar_high >= ema * 0.998 and bar_close < ema:
                    touches_15 += 1
        
        if touches_15 >= 2:
            score += 1
            reasons.append(f"15m EMA21 confirmed {touches_15}x")
    
    score = min(8, score)
    if score == 0:
        return 1, "no recent EMA bounce signal"
    
    return score, " | ".join(reasons)
