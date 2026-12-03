"""Stop-loss and take-profit selection (P1-P4, three-segment TP)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail, TradeLevels
from backend.modules.opportunities.indicators import detect_swing_points, calc_atr, calc_ema, calc_rsi

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _detect_effective_ema(df, direction, lookback=40):
    """Find which EMA the market respects most in recent price action.
    
    Returns: (effective_ema, touch_count) e.g. ("ema21", 3) or (None, 0)
    """
    if df is None or len(df) < lookback + 55:
        return None, 0
    
    from backend.modules.opportunities.indicators import calc_ema
    ema21 = calc_ema(df, 21).values
    ema55 = calc_ema(df, 55).values
    recent = slice(-lookback, None)
    
    touches_21 = 0
    touches_55 = 0
    
    for i in range(len(df) - lookback, len(df) - 2):
        bar_high = df["high"].iloc[i]
        bar_low = df["low"].iloc[i]
        e21 = ema21[i]
        e55 = ema55[i]
        
        if direction == "long":
            # Support: low wicks to EMA then bounces
            if bar_low <= e21 * 1.005 and df["close"].iloc[i] > e21:
                touches_21 += 1
            if bar_low <= e55 * 1.005 and df["close"].iloc[i] > e55:
                touches_55 += 1
        else:
            # Resistance: high wicks to EMA then drops
            if bar_high >= e21 * 0.995 and df["close"].iloc[i] < e21:
                touches_21 += 1
            if bar_high >= e55 * 0.995 and df["close"].iloc[i] < e55:
                touches_55 += 1
    
    if touches_21 >= touches_55 and touches_21 >= 1:
        return "ema21", touches_21
    elif touches_55 >= 1:
        return "ema55", touches_55
    return None, 0


def _ema_alignment_score(swing_price, df, direction, effective_ema, ema_touches):
    """Score how well a swing point aligns with the market's respected EMA.
    
    Returns: 0-3 points
    """
    if df is None or effective_ema is None:
        return 0
    
    from backend.modules.opportunities.indicators import calc_ema
    period = 21 if effective_ema == "ema21" else 55
    ema_vals = calc_ema(df, period).values
    
    recent_ema = ema_vals[-1]
    
    if direction == "long":
        aligned = swing_price > recent_ema  # low must be above EMA
    else:
        aligned = swing_price < recent_ema  # high must be below EMA
    
    if not aligned:
        return 0
    
    if 2 <= ema_touches <= 4:
        return 3  # confirmed effective
    elif ema_touches == 1:
        return 1  # forming
    else:
        return 1  # over-tested, weakening


def _structure_sequence_score(df, swing_price, direction, lookback=60):
    """Check if a swing point participates in HH/HL or LH/LL structure.
    
    Returns: 0-3 points
    """
    from backend.modules.opportunities.indicators import detect_swing_points
    
    if df is None or len(df) < lookback:
        return 0
    
    sw = detect_swing_points(df, lookback=5)
    
    if direction == "long":
        # Check HH/HL: find this low, check if next high > prev high and this low > prev low
        lows = sw[sw["swing_low"]]["low"].values[-40:]
        highs = sw[sw["swing_high"]]["high"].values[-40:]
        
        hl_count = 0  # higher low count
        hh_count = 0  # higher high count
        for i in range(1, min(len(lows), len(highs))):
            if highs[i] > highs[i-1]:
                hh_count += 1
            if lows[i] > lows[i-1]:
                hl_count += 1
        
        if hh_count >= 2 and hl_count >= 2:
            return 3  # full HH/HL structure
        elif hl_count >= 2:
            return 1  # HL only
    else:
        highs = sw[sw["swing_high"]]["high"].values[-40:]
        lows = sw[sw["swing_low"]]["low"].values[-40:]
        
        lh_count = 0
        ll_count = 0
        for i in range(1, min(len(highs), len(lows))):
            if highs[i] < highs[i-1]:
                lh_count += 1
            if lows[i] < lows[i-1]:
                ll_count += 1
        
        if lh_count >= 2 and ll_count >= 2:
            return 3  # full LH/LL structure
        elif lh_count >= 2:
            return 1  # LH only
    
    return 0

