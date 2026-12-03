"""Range-market scoring pipeline ? scores all 18 indicators with range weights.

Called by orchestrator.score_symbol() when market_type == "range".
Completely independent from trend_score.py ? no cross-imports.
"""
import os

from .shared import TREND_WEIGHTS, _detail
from .range import (
    _score_range_structure, _score_range_ema, _score_range_adx, _score_range_mtf,
    _score_range_extreme, _score_range_rsi_slope, _score_range_macd, _score_range_volume,
    _score_range_sr, _score_range_distance, _score_range_rr,
    score_range_wick, score_range_ema_bounce,
)
from .risk import _score_risk_volatility
from .context import _score_context_funding, _score_context_btc, _score_context_fear_greed


def score_indicators(c, ohlcv_data, direction, df_1d, df_4h, tl, sr_result, atr_pct, btc_change, fg, tier_map):
    """Score all 18 indicators with range-market logic. Mutates c in place, returns c.
    
    Order follows RANGE_TIER: S(??/??/??) ? A(????) ? B(????) ? C(??)
    """
    c.total = 0.0

    # === S-tier (x2.5): Environment + Trading + Entry core ===
    # Env: C2 distance to boundary, C1 S/R quality, D2 volatility
    s_c2, r_c2 = _score_range_distance(sr_result, c.price, direction)
    c.details.append(_detail("C2_distance", "Distance to S/R", "S", s_c2, 5, r_c2))
    c.total += s_c2 * TREND_WEIGHTS[tier_map["C2_distance"]]

    s_c1, r_c1 = _score_range_sr(sr_result, c.price, direction)
    c.details.append(_detail("C1_sr", "S/R quality", "S", s_c1, 8, r_c1))
    c.total += s_c1 * TREND_WEIGHTS[tier_map["C1_sr"]]

    s_d2, r_d2 = _score_risk_volatility(atr_pct)
    c.details.append(_detail("D2_vol", "Volatility", "S", s_d2, 4, r_d2))
    c.total += s_d2 * TREND_WEIGHTS[tier_map["D2_vol"]]

    # Trading: B2 RSI extreme
    s_b2, r_b2 = _score_range_extreme(ohlcv_data, direction)
    c.details.append(_detail("B2_extreme", "RSI extreme", "S", s_b2, 7, r_b2))
    c.total += s_b2 * TREND_WEIGHTS[tier_map["B2_extreme"]]

    # Entry: B5 wick rejection at boundary
    s_wick, r_wick = score_range_wick(ohlcv_data, direction, sr_result)
    c.details.append(_detail("B5_wick", "Wick quality", "S", s_wick, 8, r_wick))
    c.total += s_wick * TREND_WEIGHTS[tier_map["B5_wick"]]

    # === A-tier (x2.0): Trading + Entry confirmation ===
    s_b1, r_b1 = _score_range_rsi_slope(ohlcv_data, direction)
    c.details.append(_detail("B1_rsi_slope", "RSI slope", "A", s_b1, 8, r_b1))
    c.total += s_b1 * TREND_WEIGHTS[tier_map["B1_rsi_slope"]]

    s_a3, r_a3 = _score_range_adx(df_1d)
    c.details.append(_detail("A3_adx", "ADX", "A", s_a3, 8, r_a3))
    c.total += s_a3 * TREND_WEIGHTS[tier_map["A3_adx"]]

    s_ema_b, r_ema_b = score_range_ema_bounce(ohlcv_data, direction, tl.entry_price)
    c.details.append(_detail("B6_ema", "EMA bounce", "A", s_ema_b, 8, r_ema_b))
    c.total += s_ema_b * TREND_WEIGHTS[tier_map["B6_ema"]]

    # === B-tier (x1.0): Entry auxiliary ===
    s_b3, r_b3 = _score_range_macd(ohlcv_data, direction)
    c.details.append(_detail("B3_macd", "MACD", "B", s_b3, 6, r_b3))
    c.total += s_b3 * TREND_WEIGHTS[tier_map["B3_macd"]]

    s_b4, r_b4 = _score_range_volume(df_1d, c.symbol, direction)
    c.details.append(_detail("B4_volume", "Volume", "B", s_b4, 4, r_b4))
    c.total += s_b4 * TREND_WEIGHTS[tier_map["B4_volume"]]

    s_c3, r_c3 = _score_range_rr(tl.rr_tp2)
    c.details.append(_detail("C3_rr", "R:R", "B", s_c3, 7, r_c3))
    c.total += s_c3 * TREND_WEIGHTS[tier_map["C3_rr"]]

    # === C-tier (x0.5): Trend indicators suppressed + environment ===
    s_a1, r_a1 = _score_range_structure(df_1d, df_4h)
    c.details.append(_detail("A1_structure", "struct+EMA", "C", s_a1, 12, r_a1))
    c.total += s_a1 * TREND_WEIGHTS[tier_map["A1_structure"]]

    s_a2, r_a2 = _score_range_ema(df_1d, df_4h)
    c.details.append(_detail("A2_ema", "EMA alignment", "C", s_a2, 10, r_a2))
    c.total += s_a2 * TREND_WEIGHTS[tier_map["A2_ema"]]

    s_a4, r_a4 = _score_range_mtf(ohlcv_data, direction)
    c.details.append(_detail("A4_mtf", "MTF consistency", "C", s_a4, 5, r_a4))
    c.total += s_a4 * TREND_WEIGHTS[tier_map["A4_mtf"]]

    c.details.append(_detail("D3_corr", "Correlation", "C", 3, 3, "??(????)"))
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