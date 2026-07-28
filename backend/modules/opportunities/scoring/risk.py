"""Risk scoring indicators (D1-D3, max 15)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import detect_swing_points, detect_patterns

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_risk_stop(df_4h, direction, entry, stop):
    """D1: Stop loss validity (0-8)"""
    if df_4h is None or len(df_4h) < 30:
        return 4, "no 4H data"
    # Check if stop is at a valid swing point
    sw = detect_swing_points(df_4h, lookback=5)
    if direction == "long":
        sls = sw[sw["swing_low"]]
        if len(sls) > 0:
            nearest_sl = sls["low"].iloc[-1]
            if stop <= nearest_sl * 1.005:
                return 8, f"stop below 4H swing low ${nearest_sl:,.4f}"
    else:
        shs = sw[sw["swing_high"]]
        if len(shs) > 0:
            nearest_sh = shs["high"].iloc[-1]
            if stop >= nearest_sh * 0.995:
                return 8, f"stop above 4H swing high ${nearest_sh:,.4f}"
    # Also check pattern
    pat = detect_patterns(df_4h, lookback=30)
    if pat:
        if direction == "long" and pat["pattern"] == "double_bottom":
            if stop <= pat["level"] * 1.005:
                return 8, f"stop below {pat['desc']}"
        elif direction == "short" and pat["pattern"] == "double_top":
            if stop >= pat["level"] * 0.995:
                return 8, f"stop above {pat['desc']}"
    return 4, "ATR-based stop (fallback)"


def _score_risk_volatility(atr_pct):
    """D2: ATR volatility (0-4)"""
    if atr_pct > 7: return 0, f"ATR {atr_pct}% extreme"
    if 2 <= atr_pct <= 4: return 4, f"ATR {atr_pct}% optimal"
    if atr_pct < 2: return 3, f"ATR {atr_pct}% low"
    if 4 < atr_pct <= 5: return 3, f"ATR {atr_pct}% slightly high"
    if 5 < atr_pct <= 7: return 1, f"ATR {atr_pct}% high"
    return 2, f"ATR {atr_pct}%"


def _score_risk_correlation(symbol, top_picks):
    """D3: Correlation diversification (0-3)"""
    # Simplified: check if same asset_type as top picks
    if not top_picks:
        return 3, "no overlap"
    same_type = [p for p in top_picks if p["asset_type"] == symbol.get("asset_type", "")]
    if len(same_type) >= 2:
        return 1, f"overlap with {len(same_type)} same-type picks"
    elif len(same_type) == 1:
        return 2, "slight overlap"
    return 3, "diversified"


