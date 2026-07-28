"""Momentum scoring indicators (B1-B4, max 25)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import calc_rsi, calc_ema, calc_macd, detect_divergence, check_volume_confirmation, mtf_weight, calc_rsi_slope, calc_adx

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_momentum_rsi(ohlcv_data, direction):
    """B1: RSI slope MTF (0-8 base, MTF weighted)"""
    w_map = {"1d": 3, "4h": 4, "1h": 3}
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
    """B2: RSI extreme zones (0-7 base, MTF weighted)"""
    w_map = {"1d": 2, "4h": 1, "1h": 2}
    score = 0
    parts = []
    total_w = sum(w_map.values())
    for tf, w_base in w_map.items():
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 20:
            continue
        rsi = round(float(calc_rsi(df).dropna().iloc[-1]), 1)
        if direction == "long":
            if rsi < 25: s = w_base * 1.5
            elif rsi < 30: s = w_base * 1.2
            elif rsi < 35: s = w_base * 0.8
            else: s = 0
        else:
            if rsi > 75: s = w_base * 1.5
            elif rsi > 70: s = w_base * 1.2
            elif rsi > 65: s = w_base * 0.8
            else: s = 0
        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{rsi}")
    return round(min(7, score / total_w * 7), 1), " | ".join(parts)


def _score_momentum_macd(ohlcv_data, direction):
    """B3: MACD signal (0-6 base, MTF weighted)"""
    total = 0
    parts = []
    for tf, w_base in [("4h", 4), ("1h", 3)]:
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 40:
            continue
        ml, sl, hist = calc_macd(df)
        ml_now, sl_now = ml.iloc[-1], sl.iloc[-1]
        ml_prev, sl_prev = ml.iloc[-2], sl.iloc[-2]
        hist_now, hist_prev = hist.iloc[-1], hist.iloc[-2]
        crossed_up = ml_prev <= sl_prev and ml_now > sl_now
        crossed_down = ml_prev >= sl_prev and ml_now < sl_now
        momentum_up = hist_now > hist_prev
        if direction == "long":
            if crossed_up and momentum_up: s = w_base
            elif crossed_up: s = w_base * 0.7
            elif momentum_up: s = w_base * 0.4
            else: s = 0
        else:
            if crossed_down and not momentum_up: s = w_base
            elif crossed_down: s = w_base * 0.7
            elif not momentum_up: s = w_base * 0.4
            else: s = 0
        w = mtf_weight(tf)
        total += s * w
        parts.append(f"{tf.upper()}:macd={'up' if crossed_up else 'down' if crossed_down else 'flat'}")
    return round(min(6, total / 7 * 6), 1), " | ".join(parts)


def _score_momentum_volume(df_1d, symbol, direction):
    """B4: Volume confirmation (0-4)"""
    major = {"BTC": 4, "ETH": 4, "SOL": 3, "BNB": 3, "XRP": 3}
    if symbol not in major and df_1d is not None:
        return major.get(symbol, 2), "non-major"
    if df_1d is None or "volume" not in df_1d.columns or len(df_1d) < 23:
        return 2, "no vol data"
    avg = float(df_1d["volume"].rolling(20).mean().iloc[-1])
    last = float(df_1d["volume"].iloc[-1])
    ratio = last / avg if avg > 0 else 1
    bullish = float(df_1d["close"].iloc[-1]) > float(df_1d["open"].iloc[-1])
    aligned = (direction == "long" and bullish) or (direction == "short" and not bullish)
    if ratio >= 1.5 and aligned: s = 4
    elif ratio >= 1.2 and aligned: s = 3
    elif aligned: s = 2
    else: s = 1
    return s, f"vol ratio {ratio:.1f}x aligned={aligned}"

