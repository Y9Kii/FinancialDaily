"""Trend-market scoring pipeline — scores all 18 indicators with trend weights.

Called by orchestrator.score_symbol() when market_type == "trend".
Completely independent from range_score.py — no cross-imports.
"""
import os

from .shared import TREND_WEIGHTS, _detail
from .trend import (
    _score_trend_structure, _score_trend_ema, _score_trend_adx, _score_trend_mtf_consistency,
    _score_momentum_rsi, _score_momentum_extreme, _score_momentum_macd, _score_momentum_volume,
    _score_position_sr, _score_position_distance, _score_position_rr_v81,
    score_wick_quality, score_ema_bounce,
)
from .risk import _score_risk_volatility
from .context import _score_context_funding, _score_context_btc, _score_context_fear_greed


def score_indicators(c, ohlcv_data, direction, df_1d, df_4h, tl, sr_result, atr_pct, btc_change, fg, tier_map):
    """Score all 18 indicators with trend-market logic. Mutates c in place, returns c."""
    c.total = 0.0

    # S-tier (x2.5)
    s_a1, r_a1 = _score_trend_structure(df_1d, df_4h)
    c.details.append(_detail("A1_structure", "struct+EMA", "S", s_a1, 12, r_a1))
    c.total += s_a1 * TREND_WEIGHTS[tier_map["A1_structure"]]

    s_a2, r_a2 = _score_trend_ema(df_1d, df_4h)
    c.details.append(_detail("A2_ema", "EMA alignment", "S", s_a2, 10, r_a2))
    c.total += s_a2 * TREND_WEIGHTS[tier_map["A2_ema"]]

    s_a3, r_a3 = _score_trend_adx(df_1d)
    c.details.append(_detail("A3_adx", "ADX", "S", s_a3, 8, r_a3))
    c.total += s_a3 * TREND_WEIGHTS[tier_map["A3_adx"]]

    s_c3, r_c3 = _score_position_rr_v81(tl.rr_tp2)
    c.details.append(_detail("C3_rr", "R:R", "S", s_c3, 7, r_c3))
    c.total += s_c3 * TREND_WEIGHTS[tier_map["C3_rr"]]

    # A-tier (x2.0)
    s_a4, r_a4 = _score_trend_mtf_consistency(ohlcv_data, direction)
    c.details.append(_detail("A4_mtf", "MTF consistency", "A", s_a4, 5, r_a4))
    c.total += s_a4 * TREND_WEIGHTS[tier_map["A4_mtf"]]

    s_b2, r_b2 = _score_momentum_extreme(ohlcv_data, direction)
    c.details.append(_detail("B2_extreme", "RSI extreme", "B", s_b2, 7, r_b2))
    c.total += s_b2 * TREND_WEIGHTS[tier_map["B2_extreme"]]

    s_c1, r_c1 = _score_position_sr(sr_result, c.price, direction)
    c.details.append(_detail("C1_sr", "S/R quality", "A", s_c1, 8, r_c1))
    c.total += s_c1 * TREND_WEIGHTS[tier_map["C1_sr"]]

    # B-tier (x1.0)
    s_b1, r_b1 = _score_momentum_rsi(ohlcv_data, direction)
    c.details.append(_detail("B1_rsi_slope", "RSI slope", "B", s_b1, 8, r_b1))
    c.total += s_b1 * TREND_WEIGHTS[tier_map["B1_rsi_slope"]]

    s_b3, r_b3 = _score_momentum_macd(ohlcv_data, direction)
    c.details.append(_detail("B3_macd", "MACD", "C", s_b3, 6, r_b3))
    c.total += s_b3 * TREND_WEIGHTS[tier_map["B3_macd"]]

    s_c2, r_c2 = _score_position_distance(sr_result, c.price, direction)
    c.details.append(_detail("C2_distance", "Distance to S/R", "B", s_c2, 5, r_c2))
    c.total += s_c2 * TREND_WEIGHTS[tier_map["C2_distance"]]

    s_wick, r_wick = score_wick_quality(ohlcv_data, direction, sr_result)
    c.details.append(_detail("B5_wick", "Wick quality", "B", s_wick, 8, r_wick))
    c.total += s_wick * TREND_WEIGHTS[tier_map["B5_wick"]]

    s_ema_b, r_ema_b = score_ema_bounce(ohlcv_data, direction, tl.entry_price)
    c.details.append(_detail("B6_ema", "EMA bounce", "A", s_ema_b, 8, r_ema_b))
    c.total += s_ema_b * TREND_WEIGHTS[tier_map["B6_ema"]]

    # C-tier (x0.5)
    s_b4, r_b4 = _score_momentum_volume(df_1d, c.symbol, direction)
    c.details.append(_detail("B4_volume", "Volume", "B", s_b4, 4, r_b4))
    c.total += s_b4 * TREND_WEIGHTS[tier_map["B4_volume"]]

    s_d2, r_d2 = _score_risk_volatility(atr_pct)
    c.details.append(_detail("D2_vol", "Volatility", "C", s_d2, 4, r_d2))
    c.total += s_d2 * TREND_WEIGHTS[tier_map["D2_vol"]]

    c.details.append(_detail("D3_corr", "Correlation", "C", 3, 3, "正常(简化评估)"))
    c.total += 3 * TREND_WEIGHTS[tier_map["D3_corr"]]

    funding_rate = None
    if c.asset_type == "crypto" and os.environ.get("FD_SKIP_FUNDING") != "1":
        try:
            import urllib.request, json
            pair = c.symbol + "USDT"
            url = f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={pair}"
            data = json.loads(urllib.request.urlopen(url, timeout=3).read())
            funding_rate = float(data.get("lastFundingRate", 0))
        except:
            pass
    s_e1, r_e1 = _score_context_funding(funding_rate)
    c.details.append(_detail("E1_funding", "Funding rate", "C", s_e1, 2, r_e1))
    c.total += s_e1 * TREND_WEIGHTS[tier_map["E1_funding"]]

    s_e2, r_e2 = _score_context_btc(btc_change, direction)
    c.details.append(_detail("E2_btc", "BTC correlation", "C", s_e2, 2, r_e2))
    c.total += s_e2 * TREND_WEIGHTS[tier_map["E2_btc"]]

    s_e3, r_e3 = _score_context_fear_greed(fg)
    c.details.append(_detail("E3_fg", "Fear & Greed", "C", s_e3, 1, r_e3))
    c.total += s_e3 * TREND_WEIGHTS[tier_map["E3_fg"]]

    c.total = round(c.total, 1)
    return c
