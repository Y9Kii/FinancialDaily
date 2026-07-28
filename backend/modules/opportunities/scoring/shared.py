"""Shared types, dataclasses and utility functions."""
from dataclasses import dataclass, field
from typing import Optional
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, detect_swing_points, calc_atr, calc_rsi, calc_ema, calc_adx, detect_regime, check_mtf_consistency

# Category weights (0-100 scale)
CAT = {"trend": 35, "momentum": 25, "position": 20, "risk": 15, "context": 5}
TOTAL = sum(CAT.values())

@dataclass
class IndicatorDetail:
    name: str; label: str; category: str
    score_0_100: float; max_score: int; rationale: str = ""

@dataclass
class TradeLevels:
    entry_price: float = 0; stop_loss: float = 0; take_profit: float = 0
    entry_cycle: str = ""; entry_rationale: str = ""; stop_rationale: str = ""; target_rationale: str = ""
    partial_tp_enabled: bool = False; partial_tp1: float = 0; partial_tp1_ratio: float = 0.25
    partial_tp1_rationale: str = ""; partial_tp2: float = 0; partial_tp2_ratio: float = 0.50
    partial_tp2_rationale: str = ""; move_stop_to_entry: bool = False
    trailing_stop_enabled: bool = False; rr_tp2: float = 0

@dataclass
class TradeTypeInfo:
    trend_mode: str = ""; entry_mode: str = ""; risk_grade: str = ""
    position_pct: float = 0; rr_multiplier: float = 0; entry_coefficient: float = 1.0

@dataclass
class Scorecard:
    symbol: str; asset_type: str; price: float = 0; change_24h: float = 0
    direction: str = "wait"; cycle_label: str = ""
    total: float = 0; total_raw: float = 0
    trade_type: Optional[TradeTypeInfo] = None
    trade_levels: Optional[TradeLevels] = None
    details: list = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    risk_tags: list[str] = field(default_factory=list)
    regime_1d: str = ""
    regime_4h: str = ""
    regime_1h: str = ""
    trade_logic: str = ""
    bear_case: str = ""
    invalidation: str = ""


def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category,
                           score_0_100=round(score, 1), max_score=int(max_s), rationale=rationale)



def _compute_final_grade(score, base_grade):
    """Grade = score-driven, with base_grade capable of +1 bump.
    
    Score bands: SSS>=75, SS>=65, S>=55, A>=40, B>=0
    Base grade can bump score up by 1 level if base > score AND score >= 30.
    Score below 30 never gets bumped (indicators are just too bad).
    """
    grade_order = ["B", "A", "S", "SS", "SSS"]
    
    if score >= 75:    score_idx = 4
    elif score >= 65:  score_idx = 3
    elif score >= 55:  score_idx = 2
    elif score >= 40:  score_idx = 1
    else:              score_idx = 0
    
    base_idx = grade_order.index(base_grade) if base_grade in grade_order else 2
    
    # Base can bump score up by 1, but only if score is minimally viable (>=30)
    if base_idx > score_idx and score >= 30:
        final_idx = min(score_idx + 1, 4)
    else:
        final_idx = score_idx
    

def _detect_trade_type(ohlcv_data, direction, df_1d, df_4h, df_1h):
    """Classify into one of 16 trade types."""
    tt = TradeTypeInfo()

    def tf_trend(df):
        if df is None or len(df) < 55:
            return "neutral"
        struct = check_market_structure(df, lookback=5)
        ema = check_ema_alignment(df)
        if struct["direction"] == "bullish" or ema == "bullish":
            return "bullish"
        elif struct["direction"] == "bearish" or ema == "bearish":
            return "bearish"
        return "neutral"

    big_trend = tf_trend(df_1d)
    small_trend = tf_trend(df_1h)
    td = "bullish" if direction == "long" else "bearish"

    if big_trend == td and small_trend == td:
        tt.trend_mode = "shun_da_shun_xiao"
    elif big_trend == td and small_trend != td:
        tt.trend_mode = "shun_da_ni_xiao"
    elif big_trend != td and small_trend == td:
        tt.trend_mode = "shun_xiao_ni_da"
    else:
        tt.trend_mode = "ni_da_ni_xiao"

    # Entry mode: extreme RSI = left-side (anticipatory)
    is_left_big = False; is_left_small = False
    if df_4h is not None and len(df_4h) >= 20:
        rsi_4h = float(calc_rsi(df_4h).dropna().iloc[-1])
        is_left_big = (direction == "long" and rsi_4h < 40) or (direction == "short" and rsi_4h > 60)
    if df_1h is not None and len(df_1h) >= 20:
        rsi_1h = float(calc_rsi(df_1h).dropna().iloc[-1])
        is_left_small = (direction == "long" and rsi_1h < 35) or (direction == "short" and rsi_1h > 65)

    if not is_left_big and not is_left_small:
        tt.entry_mode = "da_you_xiao_you"
    elif not is_left_big and is_left_small:
        tt.entry_mode = "da_you_xiao_zuo"
    elif is_left_big and not is_left_small:
        tt.entry_mode = "da_zuo_xiao_you"
    else:
        tt.entry_mode = "da_zuo_xiao_zuo"

    # Lookup table: (trend_mode, entry_mode) -> (grade, pos_pct, rr_mult, entry_coef)
    table = {
        ("shun_da_shun_xiao", "da_you_xiao_you"): ("SSS", 2.0, 1.5, 1.0),
        ("shun_da_shun_xiao", "da_you_xiao_zuo"): ("SS", 1.4, 1.8, 0.95),
        ("shun_da_shun_xiao", "da_zuo_xiao_you"): ("S", 1.0, 2.2, 0.85),
        ("shun_da_shun_xiao", "da_zuo_xiao_zuo"): ("A", 0.6, 2.5, 0.7),
        ("shun_da_ni_xiao", "da_you_xiao_you"): ("SS", 1.6, 3.0, 0.8),
        ("shun_da_ni_xiao", "da_you_xiao_zuo"): ("S", 1.1, 3.5, 0.7),
        ("shun_da_ni_xiao", "da_zuo_xiao_you"): ("A", 0.8, 4.0, 0.5),
        ("shun_da_ni_xiao", "da_zuo_xiao_zuo"): ("B", 0.5, 4.5, 0.3),
        ("shun_xiao_ni_da", "da_you_xiao_you"): ("A", 0.8, 3.5, 0.4),
        ("shun_xiao_ni_da", "da_you_xiao_zuo"): ("A", 0.6, 4.0, 0.4),
        ("shun_xiao_ni_da", "da_zuo_xiao_you"): ("B", 0.4, 4.5, 0.3),
        ("shun_xiao_ni_da", "da_zuo_xiao_zuo"): ("B", 0.3, 5.0, 0.3),
        ("ni_da_ni_xiao", "da_you_xiao_you"): ("B", 0.3, 5.0, 0.0),
    }
    # Regime adjustment
    ranging_count = 0
    for tf_key in ["1d", "4h", "1h"]:
        df_tf = ohlcv_data.get(tf_key)
        if df_tf is not None and len(df_tf) >= 55:
            reg = detect_regime(df_tf)
            if reg.get("regime") == "ranging":
                ranging_count += 1
    
    key = (tt.trend_mode, tt.entry_mode)
    if key in table:
        tt.risk_grade, tt.position_pct, tt.rr_multiplier, tt.entry_coefficient = table[key]
        # Ranging position reduction
        if ranging_count >= 2:
            tt.position_pct = round(tt.position_pct * 0.4, 1)
        elif ranging_count == 1:
            tt.position_pct = round(tt.position_pct * 0.7, 1)
        # F6: Volatility-targeted sizing cap
        # position_pct from table is ceiling; actual size capped by vol target
        # We'll apply the vol cap later in score_symbol with atr_pct
    else:
        tt.risk_grade = "EXCLUDED"
        tt.position_pct = 0

    return tt


# ============================================================
# SCORING FUNCTIONS (0-100 base, MTF weighted)
# ============================================================


def _clean_rationale(text):
    """Clean up rationale: remove np.float64 wrappers, round numbers."""
    import re
    text = str(text)
    text = re.sub(r"np\.float64\(([\d.]+)\)", lambda m: f"{float(m.group(1)):.2f}", text)
    text = re.sub(r"(\d+\.\d{4})\d+", r"\1", text)
    return text


def _extract_number(text):
    """Extract first number from rationale text."""
    import re
    nums = re.findall(r"[\d.]+", str(text))
    return nums[0] if nums else "?"
