"""Range-market ADX scoring — inverts trend ADX logic.

Trend: ADX high = strong trend → high score.
Range: ADX low = confirms range → should score HIGH. ADX high = breakout risk → penalize.

Currently placeholder: mirrors trend ADX logic until dual-track implementation.
"""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
import numpy as np
from backend.modules.opportunities.indicators import calc_adx, calc_atr


def _score_range_adx(df_1d):
    """Range-market ADX: low ADX confirms range quality.
    Placeholder: mirrors _score_trend_adx for now.
    TODO: invert — ADX<20 should score highest.
    """
    if df_1d is None or len(df_1d) < 30:
        return 0, "数据不足"
    adx = float(calc_adx(df_1d).iloc[-1])
    h, l = df_1d["high"], df_1d["low"]
    up = h.diff(); down = -l.diff()
    p_dm = up.where((up > down) & (up > 0), 0.0)
    m_dm = down.where((down > up) & (down > 0), 0.0)
    atr_s = calc_atr(df_1d, 14)
    atr_safe = atr_s.replace(0, np.nan)
    p_di = float(100 * (p_dm.ewm(alpha=1/14, adjust=False).mean() / atr_safe).iloc[-1])
    m_di = float(100 * (m_dm.ewm(alpha=1/14, adjust=False).mean() / atr_safe).iloc[-1])
    di_spread = abs(p_di - m_di)

    if adx >= 50: base = 8
    elif adx >= 40: base = 7
    elif adx >= 30: base = 5
    elif adx >= 25: base = 3
    elif adx >= 20: base = 1
    else: base = 0

    if base >= 4:
        if di_spread >= 12: bonus = 1
        elif di_spread >= 6: bonus = 0
        else: bonus = -1
    else:
        bonus = 0

    s = max(0, min(8, base + bonus))
    di_dir = "多头" if p_di > m_di else "空头"
    return s, f"ADX={adx:.0f} +DI={p_di:.0f}/-DI={m_di:.0f}({di_dir} 差值{di_spread:.0f})"
