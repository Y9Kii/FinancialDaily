"""Trend scoring indicators (A1-A4, max 35)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, check_mtf_consistency, calc_adx, mtf_weight

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_trend_structure(df_1d, df_4h):
    """A1: Market structure (0-12 base, MTF weighted)"""
    score = 0
    parts = []
    for df, tf, max_s in [(df_1d, "1d", 12), (df_4h, "4h", 8)]:
        if df is None or len(df) < 20:
            continue
        struct = check_market_structure(df, lookback=5)
        sd, sc = struct["direction"], struct["confidence"]
        if sd == "bullish":
            s = min(max_s, sc * 3)
        elif sd == "bearish":
            s = min(max_s, sc * 3)
        else:
            s = 0
        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{sd}(conf={sc})")
    return round(min(12, score), 1), " | ".join(parts)


def _score_trend_ema(df_1d, df_4h):
    """A2: EMA alignment (0-10 base, MTF weighted)"""
    score = 0
    parts = []
    for df, tf, max_s in [(df_1d, "1d", 10), (df_4h, "4h", 7)]:
        if df is None or len(df) < 55:
            continue
        ema = check_ema_alignment(df)
        order_str = str(ema)
        if "bullish" in order_str or "bearish" in order_str:
            s = max_s
        else:
            s = 3
        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{ema}")
    return round(min(10, score), 1), " | ".join(parts)


def _score_trend_adx(df_1d):
    """A3: ADX trend strength (0-8)"""
    if df_1d is None or len(df_1d) < 30:
        return 0, "insufficient data"
    adx = float(calc_adx(df_1d).iloc[-1])
    if adx >= 40: s = 8
    elif adx >= 30: s = 6
    elif adx >= 25: s = 4
    elif adx >= 20: s = 2
    else: s = 0
    return s, f"ADX={adx:.0f}"


def _score_trend_mtf_consistency(ohlcv_data, direction):
    """A4: Multi-TF consistency (0-5)"""
    count, detail = check_mtf_consistency(ohlcv_data, direction)
    s_map = {3: 5, 2: 3, 1: 1, 0: 0}
    return s_map.get(count, 0), detail

