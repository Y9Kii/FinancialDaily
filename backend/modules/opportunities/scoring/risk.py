"""Risk scoring indicators (D1-D3, max 15)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import detect_swing_points, detect_patterns

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_risk_stop(df_4h, direction, entry, stop):
    """D1: Stop loss validity (0-8)"""
    if df_4h is None or len(df_4h) < 30:
        return 4, "无4H数据"
    # Check if stop is at a valid swing point
    sw = detect_swing_points(df_4h, lookback=5)
    if direction == "long":
        sls = sw[sw["swing_low"]]
        if len(sls) > 0:
            nearest_sl = sls["low"].iloc[-1]
            if stop <= nearest_sl * 1.005:
                return 8, f"止损在4H摆动低点${nearest_sl:,.4f}下方"
    else:
        shs = sw[sw["swing_high"]]
        if len(shs) > 0:
            nearest_sh = shs["high"].iloc[-1]
            if stop >= nearest_sh * 0.995:
                return 8, f"止损在4H摆动高点${nearest_sh:,.4f}上方"
    # Also check pattern
    pat = detect_patterns(df_4h, lookback=30)
    if pat:
        if direction == "long" and pat["pattern"] == "double_bottom":
            if stop <= pat["level"] * 1.005:
                return 8, f"止损在{pat['desc']}下方"
        elif direction == "short" and pat["pattern"] == "double_top":
            if stop >= pat["level"] * 0.995:
                return 8, f"止损在{pat['desc']}上方"
    return 4, "ATR止损(回退方案)"


def _score_risk_volatility(atr_pct):
    """D2: ATR volatility (0-4) — widened optimal zone, smooth descent."""
    if atr_pct > 7:
        return 0, f"ATR{atr_pct}% 极端"
    if 1.5 <= atr_pct <= 5:
        return 4, f"ATR{atr_pct}% 最优"
    if atr_pct < 1.5:
        return 3, f"ATR{atr_pct}% 低"
    if 5 < atr_pct <= 6:
        return 2, f"ATR{atr_pct}% 偏高"
    if 6 < atr_pct <= 7:
        return 1, f"ATR{atr_pct}% 高"
    return 2, f"ATR {atr_pct}%"


def _score_risk_correlation(symbol, top_picks):
    """D3: Correlation diversification (0-3) — smarter overlap detection."""
    if not top_picks:
        return 3, "无重叠"
    # D3 is additive: penalise only when the same sector is over-represented
    same_type = [p for p in top_picks if p.get("asset_type") == symbol.get("asset_type", "")]
    n = len(same_type)
    if n >= 4:
        return 0, f"重度重叠({n}个同类型)"
    elif n >= 3:
        return 1, f"中度重叠({n}个同类型)"
    elif n == 2:
        return 2, f"轻度重叠({n}个同类型)"
    elif n == 1:
        return 2.5, "轻微重叠"
    return 3, "分散良好"
