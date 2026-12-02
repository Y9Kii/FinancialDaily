"""Trend-market scoring ? see scoring/trend/__init__.py for exports."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, check_mtf_consistency, calc_adx, calc_atr, detect_swing_points, calc_ema, mtf_weight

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

