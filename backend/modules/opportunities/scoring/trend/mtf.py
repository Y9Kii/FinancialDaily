"""Trend-market scoring ? see scoring/trend/__init__.py for exports."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, check_mtf_consistency, calc_adx, calc_atr, detect_swing_points, calc_ema, mtf_weight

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

