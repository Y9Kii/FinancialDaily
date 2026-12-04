"""Shared types, dataclasses and utility functions."""
from dataclasses import dataclass, field
from typing import Optional
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, detect_swing_points, calc_atr, calc_rsi, calc_ema, calc_adx, detect_regime, check_mtf_consistency, rsi_thresholds
from backend.modules.opportunities.scoring.model_weights import (
    MODEL_GRADE_THRESHOLDS,
    MODEL_INTERCEPT,
    MODEL_WEIGHTS,
)

# Tier weight multipliers (S/A/B/C)
TIER = {
    "S": 2.0,
    "A": 1.5,
    "B": 1.0,
    "C": 0.5,
}

# Trend-market weights (no budget cap, pure multiplier)
TREND_WEIGHTS = {
    "S": 2.5,
    "A": 2.0,
    "B": 1.0,
    "C": 0.5,
}

# Range-market indicator tier mapping
# S: B2_extreme, C2_distance, C3_rr  -- mean-reversion core signals
# A: C1_sr, B5_wick              -- range boundary confirmation
# B: B6_ema, B1_rsi_slope, B4_volume, B3_macd, D2_vol -- auxiliary
# C: A1..A4, D3, E1..E3         -- trend indicators de-weighted
RANGE_TIER = {
    "C2_distance": "S", "C1_sr": "S", "D2_vol": "S", "B2_extreme": "S", "B5_wick": "S",
    "B1_rsi_slope": "A", "A3_adx": "A", "B6_ema": "A",
    "B3_macd": "B", "B4_volume": "B", "C3_rr": "B",
    "A1_structure": "C", "A2_ema": "C", "A4_mtf": "C",
    "D3_corr": "C", "E1_funding": "C", "E2_btc": "C", "E3_fg": "C",
}

# Trend-market indicator tier mapping (trend-following indicators UP, mean-reversion DOWN)
# S: A1_structure, A2_ema, A3_adx, C3_rr  -- trend structure/core
# A: C1_sr, A4_mtf, B6_ema           -- entry/timing confirmation
# B: C2_distance, B1_rsi_slope, B5_wick, B4_volume, B2_extreme -- auxiliary
# C: D2_vol, B3_macd, D3_corr, E1..E3 -- de-weighted, environment
TREND_TIER = {
    "A1_structure": "S", "A2_ema": "S", "A3_adx": "S", "C3_rr": "S",
    "C1_sr": "A", "A4_mtf": "A", "B6_ema": "A",
    "C2_distance": "B", "B1_rsi_slope": "B", "B5_wick": "B", "B4_volume": "B", "B2_extreme": "B",
    "D2_vol": "C", "B3_macd": "C", "D3_corr": "C", "E1_funding": "C", "E2_btc": "C", "E3_fg": "C",
}

# Tier budget allocation (total = 170)
# Each tier has a fixed point budget; indicators within each tier split by priority
TIER_BUDGET = {
    "S": 80,
    "A": 40,
    "B": 30,
    "C": 20,
}

# Per-indicator budget = tier_budget * priority_pct, rounded to int
# Based on 7-trader analysis (docs/superpowers/specs/scoring-budget-analysis.md)
INDICATOR_BUDGET = {
    # S-tier (80 pts): structure=35%, ema=28%, adx=20%, rr=17%
    "A1_structure": 28,
    "A2_ema": 22,
    "A3_adx": 16,
    "C3_rr": 14,
    # A-tier (40 pts): sr=40%, mtf=33%, rsi_extreme=27%
    "C1_sr": 16,
    "A4_mtf": 13,
    "B2_extreme": 11,
    # B-tier (30 pts): sr_dist=25%, rsi_slope=22%, ema_bounce=20%, wick=18%, macd=15%
    "C2_distance": 8,
    "B1_rsi_slope": 7,
    "B6_ema": 6,
    "B5_wick": 5,
    "B3_macd": 4,
    # C-tier (20 pts): vol=24%, volume=20%, funding=16%, btc_corr=14%, fg=14%, corr=12%
    "D2_vol": 5,
    "B4_volume": 4,
    "E1_funding": 3,
    "E2_btc": 3,
    "E3_fg": 3,
    "D3_corr": 2,
}

# EX hard-gate triggers (mark red, do not eliminate)
EX_CONDITIONS = {
    "RR_INSUFFICIENT": "R:R(TP2) below trade-type minimum",
    "EXTREME_VOLATILITY": "ATR% > 10% (crypto) / > 7% (stock)",
    "EXTREME_FUNDING": "abs(funding) > 0.1%",
    "EXTREME_ADX": "ADX < 12 or > 70",
    "EXTREME_RSI": "RSI(14d) < 15 or > 85",
}

# 分市场 × 分池的等级阈值（2026-12-03 用 12,437 条回测样本校准）
# 目标：SSS = 前 1%、SS = 前 5%、S = 前 20%（累计口径）
# 各市场独立排名，不跨市场比较；样本外会有漂移，需季度重校准
GRADE_THRESHOLDS = {
    "crypto": {
        "trend": {"SSS": 143.9, "SS": 137.0, "S": 128.2, "A": 117.6, "B": 102.3},
        "range": {"SSS": 102.9, "SS": 93.8, "S": 83.8, "A": 72.9, "B": 60.2},
    },
    "us": {
        "trend": {"SSS": 138.8, "SS": 131.4, "S": 122.5, "A": 112.3, "B": 97.9},
        "range": {"SSS": 104.2, "SS": 96.9, "S": 87.3, "A": 77.0, "B": 64.2},
    },
    "cn": {
        "trend": {"SSS": 138.3, "SS": 130.5, "S": 121.3, "A": 110.1, "B": 92.5},
        "range": {"SSS": 104.6, "SS": 97.5, "S": 87.7, "A": 76.5, "B": 64.1},
    },
}
DEFAULT_MARKET = "crypto"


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
    symbol: str; asset_type: str; market: str = DEFAULT_MARKET
    price: float = 0; change_24h: float = 0
    total_hand: float = 0; score_display: float = 0
    direction: str = "wait"; cycle_label: str = ""
    total: float = 0; total_raw: float = 0
    trade_type: Optional[TradeTypeInfo] = None
    trade_levels: Optional[TradeLevels] = None
    details: list = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    risk_tags: list[str] = field(default_factory=list)
    ex_tags: list[str] = field(default_factory=list)
    regime_1d: str = ""
    regime_4h: str = ""
    regime_1h: str = ""
    market_type: str = "trend"
    trade_logic: str = ""
    bear_case: str = ""
    invalidation: str = ""


def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category,
                           score_0_100=round(score, 1), max_score=int(max_s), rationale=rationale)


def _compute_final_grade(total_score, market_type="trend", market=DEFAULT_MARKET, scheme=None):
    """按「市场 × 池」查阈值映射等级。

    scheme=None 时按 SCORING_SCHEME 自动选择；
    "model" 用回测拟合的模型阈值，"hand" 用旧的手工加权阈值。
    """
    if scheme is None:
        scheme = SCORING_SCHEME.get(market, "model")
    table = MODEL_GRADE_THRESHOLDS if scheme == "model" else GRADE_THRESHOLDS
    market_table = table.get(market, table[DEFAULT_MARKET])
    t = market_table.get(market_type, market_table["trend"])
    if total_score >= t["SSS"]: return "SSS"
    if total_score >= t["SS"]: return "SS"
    if total_score >= t["S"]: return "S"
    if total_score >= t["A"]: return "A"
    if total_score >= t["B"]: return "B"
    return "C"


# 每个市场用哪种评分：A 股/美股有足够样本且前推检验通过；加密样本短、系数不稳，保持手工
SCORING_SCHEME = {"cn": "model", "us": "model", "crypto": "hand"}


def display_score(total, market=DEFAULT_MARKET, pool="trend", scheme=None):
    """把总分线性映射到 0–100，用于界面展示（不影响评级）。"""
    if scheme is None:
        scheme = SCORING_SCHEME.get(market, "model")
    table = MODEL_GRADE_THRESHOLDS if scheme == "model" else GRADE_THRESHOLDS
    mt = table.get(market, table[DEFAULT_MARKET])
    t = mt.get(pool, mt["trend"])
    lo, hi = t["B"], t["SSS"]
    if hi <= lo:
        return 0.0
    return round(max(0.0, min(100.0, (total - lo) / (hi - lo) * 100)), 1)


def model_total(details, market=DEFAULT_MARKET):
    """按模型权重计算总分（线性组合，权重来自回测拟合）。"""
    w = MODEL_WEIGHTS.get(market) or MODEL_WEIGHTS[DEFAULT_MARKET]
    s = MODEL_INTERCEPT.get(market, 0.0)
    for d in details:
        s += float(d.score_0_100) * w.get(d.name, 0.0)
    return round(s, 3)


def model_display_score(total, market=DEFAULT_MARKET, pool="trend"):
    """把模型总分线性映射到 0–100，用于界面展示（不影响评级）。"""
    table = MODEL_GRADE_THRESHOLDS.get(market, MODEL_GRADE_THRESHOLDS[DEFAULT_MARKET])
    t = table.get(pool, table["trend"])
    lo, hi = t["B"], t["SSS"]
    if hi <= lo:
        return 0.0
    return round(max(0.0, min(100.0, (total - lo) / (hi - lo) * 100)), 1)


def _detect_trade_type(ohlcv_data, direction, df_1d, df_4h, df_1h, vol_4h="normal", vol_1h="normal", dir_1d=None, dir_1h=None):
    """Classify into one of 16 trade types."""
    tt = TradeTypeInfo()

    # Trend alignment: compare environment/trading layer direction vs trade direction
    def trend_align(market_dir, trade_dir):
        if market_dir is None or market_dir == "wait":
            return "neutral"
        return "aligned" if market_dir == trade_dir else "opposed"

    td = "bullish" if direction == "long" else "bearish"
    big_align = trend_align(dir_1d, direction)
    small_align = trend_align(dir_1h, direction)
    if big_align == "aligned" and small_align == "aligned":
        tt.trend_mode = "shun_da_shun_xiao"
    elif big_align == "aligned" and small_align != "aligned":
        tt.trend_mode = "shun_da_ni_xiao"
    elif big_align != "aligned" and small_align == "aligned":
        tt.trend_mode = "shun_xiao_ni_da"
    else:
        tt.trend_mode = "ni_da_ni_xiao"

    # Entry mode: extreme RSI = left-side (anticipatory)
    is_left_big = False; is_left_small = False
    if df_4h is not None and len(df_4h) >= 20:
        rsi_4h = float(calc_rsi(df_4h).dropna().iloc[-1])
        lo4, hi4 = rsi_thresholds(vol_4h)
        is_left_big = (direction == "long" and rsi_4h < lo4) or (direction == "short" and rsi_4h > hi4)
    if df_1h is not None and len(df_1h) >= 20:
        rsi_1h = float(calc_rsi(df_1h).dropna().iloc[-1])
        lo1, hi1 = rsi_thresholds(vol_1h)
        is_left_small = (direction == "long" and rsi_1h < lo1) or (direction == "short" and rsi_1h > hi1)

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
    else:
        tt.risk_grade = "EXCLUDED"
        tt.position_pct = 0

    return tt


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
