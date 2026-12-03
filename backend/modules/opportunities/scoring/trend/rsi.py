"""Trend-market scoring ? see scoring/trend/__init__.py for exports."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import calc_rsi, calc_ema, calc_macd, detect_divergence, check_volume_confirmation, mtf_weight, calc_rsi_slope, calc_adx

def _score_momentum_rsi(ohlcv_data, direction):
    """B1: RSI slope MTF (0-8 base, MTF weighted)"""
    w_map = {"15m": 5, "1h": 3, "4h": 3, "1d": 2}
    score = 0
    parts = []
    total_w = sum(w_map.values())
    for tf, w_base in w_map.items():
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 20:
            continue
        slope = calc_rsi_slope(df, slope_bars=5)
        if direction == "long":
            if slope > 0.5: s = w_base
            elif slope > 0.2: s = w_base * 0.7
            elif slope > -0.2: s = w_base * 0.4
            else: s = 0
        else:
            if slope < -0.5: s = w_base
            elif slope < -0.2: s = w_base * 0.7
            elif slope < 0.2: s = w_base * 0.4
            else: s = 0
        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{slope:+.1f}")
    return round(min(8, score / total_w * 8), 1), " | ".join(parts)

def _score_momentum_extreme(ohlcv_data, direction):
    """B2: RSI extreme zones + divergence + multi-TF resonance (0-7)"""
    w_map = {"1d": 2, "4h": 1, "1h": 2}
    score = 0
    parts = []
    total_w = sum(w_map.values())
    extreme_count = 0

    for tf, w_base in w_map.items():
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 20:
            continue
        rsi = round(float(calc_rsi(df).dropna().iloc[-1]), 1)

        if direction == "long":
            if rsi < 20:      s = w_base * 1.5
            elif rsi < 25:    s = w_base * 1.3
            elif rsi < 30:    s = w_base * 1.0
            elif rsi < 35:    s = w_base * 0.6
            else:             s = 0
        else:
            if rsi > 80:      s = w_base * 1.5
            elif rsi > 75:    s = w_base * 1.3
            elif rsi > 70:    s = w_base * 1.0
            elif rsi > 65:    s = w_base * 0.6
            else:             s = 0

        div_tag = ""
        if s > 0 and tf in ("1d", "4h") and len(df) >= 60:
            div = detect_divergence(df, lookback=50)
            target = "bullish" if direction == "long" else "bearish"
            if div == target:
                s += w_base * 0.7
                div_tag = "+DIV"

        if s > 0:
            extreme_count += 1

        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{rsi}{div_tag}")

    # Normalize base score to 0-5.5 range, leaving room for resonance bonus
    normalized = score / total_w * 5.5

    # Multi-TF resonance: simultaneous extreme readings amplify conviction
    if extreme_count == 3:
        normalized += 1.5
    elif extreme_count == 2:
        normalized += 0.8
    elif extreme_count == 1 and normalized > 0:
        normalized += 0.3

    return round(min(7, normalized), 1), " | ".join(parts)

