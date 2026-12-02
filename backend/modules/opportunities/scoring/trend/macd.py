"""Trend-market scoring ? see scoring/trend/__init__.py for exports."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import calc_rsi, calc_ema, calc_macd, detect_divergence, check_volume_confirmation, mtf_weight, calc_rsi_slope, calc_adx

def _score_momentum_macd(ohlcv_data, direction):
    """B3: MACD signal (0-6 base, MTF weighted)"""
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
        hist_now, hist_prev = hist.iloc[-1], hist.iloc[-2]
        crossed_up = ml_prev <= sl_prev and ml_now > sl_now
        crossed_down = ml_prev >= sl_prev and ml_now < sl_now
        # Histogram momentum: compare recent |hist| trend (last 3 bars vs prior 3)
        hist_vals = [abs(float(hist.iloc[-i])) for i in range(7, 0, -1)]  # last 7 bars
        hist_recent = sum(hist_vals[-3:]) / 3  # avg of last 3
        hist_prior = sum(hist_vals[:3]) / 3 if len(hist_vals) >= 6 else hist_recent
        hist_accelerating = hist_recent > hist_prior * 1.1  # expanding
        hist_decelerating = hist_recent < hist_prior * 0.9  # contracting
        # Divergence check
        div = detect_divergence(df)
        div_ok = (direction == "long" and div == "bullish") or (direction == "short" and div == "bearish")
        # Scoring: cross is primary, hist momentum and divergence are bonuses
        if direction == "long":
            if crossed_up:
                s = w_base * 0.55  # golden cross base
                if hist_accelerating:
                    s += w_base * 0.25  # accelerating bonus
                if div_ok:
                    s += w_base * 0.2  # divergence bonus
            elif hist_accelerating:
                s = w_base * 0.4  # histogram momentum without cross
            elif div_ok:
                s = w_base * 0.3  # divergence only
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
        extra = '+div' if div_ok and (crossed_up or crossed_down) else ''
        parts.append(f"{tf.upper()}:{label}{extra}")
    max_possible = sum(w_base * mtf_weight(tf) for tf, w_base in tf_configs)
    scaled = total / max_possible * 6 if max_possible > 0 else 0
    return round(min(6, scaled), 1), " | ".join(parts)

