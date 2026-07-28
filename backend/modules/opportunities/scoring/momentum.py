"""Momentum scoring indicators (B1-B4, max 25)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import calc_rsi, calc_ema, calc_macd, detect_divergence, check_volume_confirmation, mtf_weight, calc_rsi_slope, calc_adx

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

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


def _score_momentum_volume(df_1d, symbol, direction):
    """B4: Volume confirmation (0-4) — all coins, granular tiers."""
    if df_1d is None or "volume" not in df_1d.columns or len(df_1d) < 23:
        return 2, "no vol data"
    avg = float(df_1d["volume"].rolling(20).mean().iloc[-1])
    last = float(df_1d["volume"].iloc[-1])
    ratio = last / avg if avg > 0 else 1
    bullish = float(df_1d["close"].iloc[-1]) > float(df_1d["open"].iloc[-1])
    aligned = (direction == "long" and bullish) or (direction == "short" and not bullish)

    if ratio >= 2.0 and aligned:
        s = 4
    elif ratio >= 1.5 and aligned:
        s = 3.5
    elif ratio >= 1.2 and aligned:
        s = 3
    elif aligned:
        s = 2.5
    elif ratio >= 1.5 and not aligned:
        s = 1
    elif not aligned:
        s = 1.5
    else:
        s = 2
    return s, f"vol {ratio:.1f}x dir={'OK' if aligned else 'vs'}"

