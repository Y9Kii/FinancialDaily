"""Trend scoring indicators (A1-A4, max 35)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, check_mtf_consistency, calc_adx, calc_atr, detect_swing_points, calc_ema, mtf_weight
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


def _score_trend_ema(df_1d, df_4h):
    """A2: EMA alignment (0-10 base, MTF weighted)"""
    score = 0
    parts = []
    for df, tf, max_s in [(df_1d, "1d", 10), (df_4h, "4h", 7)]:
        if df is None or len(df) < 55:
            continue
        ema = check_ema_alignment(df)
        # Unpack alignment result: ("bullish"/"bearish"/"neutral", {"ema21":..., ...})
        ema_dir = ema[0] if isinstance(ema, tuple) else ema
        ema_vals = ema[1] if isinstance(ema, tuple) and len(ema) > 1 else {}

        if ema_dir == "neutral" or ema_dir not in ("bullish", "bearish"):
            # Partial alignment check: maybe 3/4 EMAs are ordered?
            if ema_vals:
                e21 = ema_vals.get("ema21", 0)
                e55 = ema_vals.get("ema55", 0)
                e100 = ema_vals.get("ema100", 0)
                e200 = ema_vals.get("ema200", 0)
                if e21 > e55 > e100:  # 3/4 aligned bullish, just ema200 out of place
                    s = max_s * 0.6
                    tag = "near-bullish"
                elif e200 > e100 > e55:  # 3/4 aligned bearish
                    s = max_s * 0.6
                    tag = "near-bearish"
                elif e21 > e55:  # 2/4: short-term aligned bullish
                    s = max_s * 0.45
                    tag = "weak-bullish"
                elif e55 > e21:  # 2/4: short-term aligned bearish
                    s = max_s * 0.45
                    tag = "weak-bearish"
                else:
                    s = max_s * 0.3
                    tag = "entangled"
            else:
                s = max_s * 0.3
                tag = "neutral"
        else:
            # Perfect alignment: base = 60% of max, bonuses lift it higher
            base = max_s * 0.6
            bonus = 0
            tag_bits = []

            # EMA21 slope over last 5 bars
            if len(df) >= 10:
                ema21_series = calc_ema(df, 21)
                if len(ema21_series) >= 6:
                    slope = abs((ema21_series.iloc[-1] - ema21_series.iloc[-6]) / ema21_series.iloc[-6])
                    if slope > 0.02:    bonus += max_s * 0.25; tag_bits.append("steep")
                    elif slope > 0.01:  bonus += max_s * 0.15; tag_bits.append("firm")
                    elif slope > 0.005: bonus += max_s * 0.05; tag_bits.append("gentle")

            # EMA spread: wide spread = strong conviction
            if ema_vals:
                e21 = ema_vals.get("ema21", 0)
                e200 = ema_vals.get("ema200", 0)
                if e21 > 0 and e200 > 0:
                    spread = abs(e200 / e21 - 1)
                    if spread > 0.05:  bonus += max_s * 0.10; tag_bits.append("wide")
                    elif spread > 0.02: bonus += max_s * 0.05

            # Price position: is price on the trend-consistent side of EMA21?
            price = float(df["close"].iloc[-1])
            e21_price = ema_vals.get("ema21", price)
            if (ema_dir == "bullish" and price > e21_price) or (ema_dir == "bearish" and price < e21_price):
                bonus += max_s * 0.05; tag_bits.append("pos-ok")

            s = min(max_s, base + bonus)
            tag = ema_dir + (" [" + ",".join(tag_bits) + "]" if tag_bits else "")

        w = mtf_weight(tf)
        score += s * w
        parts.append(f"{tf.upper()}:{tag}")
    return round(min(10, score), 1), " | ".join(parts)


def _score_trend_adx(df_1d):
    """A3: ADX trend strength (0-8)"""
    if df_1d is None or len(df_1d) < 30:
        return 0, "insufficient data"
    adx = float(calc_adx(df_1d).iloc[-1])
    # Compute +DI/-DI for directional clarity
    h, l = df_1d["high"], df_1d["low"]
    up = h.diff(); down = -l.diff()
    p_dm = up.where((up > down) & (up > 0), 0.0)
    m_dm = down.where((down > up) & (down > 0), 0.0)
    atr_s = calc_atr(df_1d, 14)
    atr_safe = atr_s.replace(0, np.nan)
    p_di = float(100 * (p_dm.ewm(alpha=1/14, adjust=False).mean() / atr_safe).iloc[-1])
    m_di = float(100 * (m_dm.ewm(alpha=1/14, adjust=False).mean() / atr_safe).iloc[-1])
    di_spread = abs(p_di - m_di)

    # Base ADX score with finer gradient
    if adx >= 50: base = 8
    elif adx >= 40: base = 7
    elif adx >= 30: base = 5
    elif adx >= 25: base = 3
    elif adx >= 20: base = 1
    else: base = 0

    # DI spread modifier: clear directional bias amplifies trend quality
    # Low spread with high ADX = choppy/volatile without direction → penalty
    if base >= 4:
        if di_spread >= 12: bonus = 1
        elif di_spread >= 6: bonus = 0
        else: bonus = -1
    else:
        bonus = 0

    s = max(0, min(8, base + bonus))
    di_dir = "bull" if p_di > m_di else "bear"
    return s, f"ADX={adx:.0f} +DI={p_di:.0f}/-DI={m_di:.0f}({di_dir} Δ{di_spread:.0f})"


def _score_trend_mtf_consistency(ohlcv_data, direction):
    """A4: Multi-TF consistency (0-5) - weighted by TF tier + ADX trend strength"""
    results = {}
    for tf in ["1d", "4h", "1h"]:
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 55:
            results[tf] = {"ok": False, "dir": "?", "adx": 0}
            continue
        alignment = check_ema_alignment(df)
        align_dir = alignment[0] if isinstance(alignment, tuple) else str(alignment)
        ok = (direction == "long" and align_dir == "bullish") or (direction == "short" and align_dir == "bearish")
        adx = float(calc_adx(df).iloc[-1]) if len(df) >= 30 else 0
        results[tf] = {"ok": ok, "dir": align_dir, "adx": adx}

    consistent = frozenset(tf for tf, r in results.items() if r["ok"])

    # Base score by TF combination pattern - weighted by TF significance
    patterns = {
        frozenset({"1d", "4h", "1h"}): 5,
        frozenset({"1d", "4h"}):        4,
        frozenset({"1d", "1h"}):        3,
        frozenset({"4h", "1h"}):        2.5,
        frozenset({"1d"}):             2,
        frozenset({"4h"}):             1.5,
        frozenset({"1h"}):             1,
        frozenset():                   0,
    }
    base = patterns.get(consistent, 0)

    # ADX trend-strength bonus on consistent TFs
    if len(consistent) >= 2:
        strong = sum(1 for tf in consistent if results[tf]["adx"] >= 25)
        if strong >= 2:
            base = min(5, base + 1)
        elif strong >= 1:
            base = min(5, base + 0.5)

    # Build detail string
    parts = []
    for tf in ["1d", "4h", "1h"]:
        r = results.get(tf, {})
        sym = "+" if r.get("ok") else "-"
        adx_str = f"ADX{r['adx']:.0f}" if r.get("adx", 0) > 0 else "?"
        parts.append(f"{tf.upper()}:{sym}({adx_str})")

    return round(min(5, base), 1), " | ".join(parts)

