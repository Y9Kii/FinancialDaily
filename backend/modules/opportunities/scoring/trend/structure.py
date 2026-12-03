"""Trend-market scoring ? see scoring/trend/__init__.py for exports."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, check_mtf_consistency, calc_adx, calc_atr, detect_swing_points, calc_ema, mtf_weight

def _score_trend_structure(df_1d, df_4h):
    """A1: Market structure (0-12 base, MTF weighted)"""
    score = 0
    parts = []
    for df, tf, max_s in [(df_1d, "1d", 12), (df_4h, "4h", 8)]:
        if df is None or len(df) < 20:
            continue
        struct = check_market_structure(df, lookback=5)
        sd, sc = struct["direction"], struct["confidence"]
        if sd == "neutral":
            s = 0
            parts.append(f"{tf.upper()}:neutral")
            w = mtf_weight(tf)
            score += s * w
            continue

        # 1. Base score from confidence (0-4 scaled to 0-max_s)
        base = sc * (max_s / 4)

        # 2. Recency: how many bars since the last relevant swing point?
        swings = detect_swing_points(df, lookback=5)
        col = "swing_low" if sd == "bullish" else "swing_high"
        recent = swings[col].iloc[-20:]
        bars_since = 20
        if recent.any():
            last_idx = recent[recent].index[-1]
            bars_since = len(df) - df.index.get_loc(last_idx) - 1

        if bars_since <= 2:
            recency = 2.0
        elif bars_since <= 5:
            recency = 1.5
        elif bars_since <= 10:
            recency = 0.5
        else:
            recency = 0

        # 3. Ratio bonus: high dominance of prevailing direction
        import re
        m = re.search(r'ratio\s+(\d+)%', struct.get("details", ""))
        ratio_bonus = 0
        if m:
            pct = int(m.group(1))
            if pct >= 80:   ratio_bonus = 1.5
            elif pct >= 67: ratio_bonus = 0.5

        s = min(max_s, base + recency + ratio_bonus)
        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{sd}(c{sc},rec={bars_since}b,{struct['details']})")
    return round(min(12, score), 1), " | ".join(parts)

