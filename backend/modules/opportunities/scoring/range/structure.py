"""Range-market structure scoring — replaces trend HH/HL with range compression/width.

Currently mirrors trend logic as placeholder.
Will be replaced with: range width, time-in-range, compression before breakout.
"""
from backend.modules.opportunities.indicators import check_market_structure, detect_swing_points, mtf_weight
import re

def _score_range_structure(df_1d, df_4h):
    """Range-market structure: zone compression instead of trend HH/HL.
    Placeholder: mirrors _score_trend_structure for now."""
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
        base = sc * (max_s / 4)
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
