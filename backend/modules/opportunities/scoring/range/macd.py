"""Range-market MACD scoring — uses histogram oscillator mode (not crossovers).

Trend: MACD crossover is primary signal.
Range: MACD histogram extremes at range boundaries are the signal.

Currently mirrors trend logic as placeholder.
"""
from backend.modules.opportunities.indicators import calc_macd, detect_divergence, mtf_weight

def _score_range_macd(ohlcv_data, direction):
    """Range-market MACD: histogram extremes at boundaries.
    Placeholder: mirrors _score_momentum_macd for now."""
    total = 0
    parts = []
    tf_configs = [("4h", 3), ("1h", 2), ("15m", 1)]
    for tf, w_base in tf_configs:
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 40:
            continue
        ml, sl, hist = calc_macd(df)
        ml_now, sl_now = ml.iloc[-1], sl.iloc[-1]
        ml_prev, sl_prev = ml.iloc[-2], sl.iloc[-2]
        crossed_up = ml_prev <= sl_prev and ml_now > sl_now
        crossed_down = ml_prev >= sl_prev and ml_now < sl_now
        hist_vals = [abs(float(hist.iloc[-i])) for i in range(7, 0, -1)]
        hist_recent = sum(hist_vals[-3:]) / 3
        hist_prior = sum(hist_vals[:3]) / 3 if len(hist_vals) >= 6 else hist_recent
        hist_accelerating = hist_recent > hist_prior * 1.1
        div = detect_divergence(df)
        div_ok = (direction == "long" and div == "bullish") or (direction == "short" and div == "bearish")
        if direction == "long":
            if crossed_up:
                s = w_base * 0.55
                if hist_accelerating:
                    s += w_base * 0.25
                if div_ok:
                    s += w_base * 0.2
            elif hist_accelerating:
                s = w_base * 0.4
            elif div_ok:
                s = w_base * 0.3
            else:
                s = 0
        else:
            if crossed_down:
                s = w_base * 0.55
                if hist_accelerating:
                    s += w_base * 0.25
                if div_ok:
                    s += w_base * 0.2
            elif hist_accelerating:
                s = w_base * 0.4
            elif div_ok:
                s = w_base * 0.3
            else:
                s = 0
        w = mtf_weight(tf)
        total += s * w
        label = 'cross' if crossed_up or crossed_down else 'accel' if hist_accelerating else 'div' if div_ok else 'none'
        parts.append(f"{tf.upper()}:{label}")
    max_possible = sum(w_base * mtf_weight(tf) for tf, w_base in tf_configs)
    scaled = total / max_possible * 6 if max_possible > 0 else 0
    return round(min(6, scaled), 1), " | ".join(parts)
