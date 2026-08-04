"""Main scoring orchestrator: score_symbol() and run_screening()."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.modules.opportunities.scoring.shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, TREND_WEIGHTS, INDICATOR_BUDGET, EX_CONDITIONS, _detail, _compute_final_grade, _detect_trade_type
from backend.modules.opportunities.scoring.trend import _score_trend_structure, _score_trend_ema, _score_trend_adx, _score_trend_mtf_consistency
from backend.modules.opportunities.scoring.momentum import _score_momentum_rsi, _score_momentum_extreme, _score_momentum_macd, _score_momentum_volume
from backend.modules.opportunities.scoring.position import _score_position_sr, _score_position_distance, _score_position_rr_v81
from backend.modules.opportunities.scoring.risk import _score_risk_volatility, _score_risk_correlation
from backend.modules.opportunities.scoring.context import _score_context_funding, _score_context_btc, _score_context_fear_greed
from backend.modules.opportunities.scoring.narratives import _generate_trade_logic, _generate_bear_case, _generate_invalidation
from backend.modules.opportunities.scoring.sl_tp import _detect_effective_ema, _ema_alignment_score, _structure_sequence_score
from backend.modules.opportunities.scoring.wick_quality import score_wick_quality
from backend.modules.opportunities.scoring.ema_bounce import score_ema_bounce
from backend.modules.opportunities.indicators import (
    detect_market_state, detect_swing_points, calc_atr, calc_adx, calc_ema, calc_rsi,
    check_market_structure, check_ema_alignment,
    detect_wicks, check_volume_confirmation, check_mtf_consistency,
    mtf_weight, detect_regime, detect_patterns
)
from backend.modules.opportunities.sr_zones import detect_sr_zones_mtf
import pandas as pd
import numpy as np
import time

def score_symbol(symbol, asset_type, ohlcv_data, prices, btc_change=0, fg=50):
    c = Scorecard(symbol=symbol, asset_type=asset_type)
    p = prices.get(symbol, {})
    c.price = p.get("price", 0)
    c.change_24h = p.get("change_24h", 0)
    if c.price <= 0 or c.price < 0.01:
        return None

    df_1d = ohlcv_data.get("1d")
    df_4h = ohlcv_data.get("4h")
    df_1h = ohlcv_data.get("1h")

    if df_1d is None or len(df_1d) < 20:
        return None

    # === LAYER 1: Environment (1d + 4h) ===
    env_1d = detect_market_state(df_1d)
    env_4h = detect_market_state(df_4h) if df_4h is not None and len(df_4h) >= 25 else None

    # Resolve direction from environment layer
    direction, env_state, env_tags = _resolve_env_direction(env_1d, env_4h)
    c.risk_tags.extend(env_tags)

    if direction == "wait":
        c.direction = "wait"
        c.risk_tags.append("NO_DIRECTION")
        c.total = 0
        return c

    c.direction = direction
    c.cycle_label = (
        f"1d[{env_1d['quadrant']}] 4h[{env_4h['quadrant'] if env_4h else 'N/A'}] | "
        f"dir:{direction} c{env_1d['confidence']} [{env_1d['source']}] {env_1d['details']}"
    )

    # === LAYER 2: Trading (1h) ===
    trade_1h = detect_market_state(df_1h) if df_1h is not None and len(df_1h) >= 25 else None

    # Position multiplier: env base x 1h trend adjustment
    env_pos_mult = env_state.get("position_mult", 1.0)
    if trade_1h:
        # If 1h direction conflicts with environment, reduce confidence
        if trade_1h["direction"] != "wait" and trade_1h["direction"] != direction:
            env_pos_mult *= 0.8
    # Regime info from multi-TF market state
    c.regime_1d = env_1d["quadrant"]
    c.regime_4h = env_4h["quadrant"] if env_4h else "N/A"
    c.regime_1h = trade_1h["quadrant"] if trade_1h else "N/A"

    c.trade_type = _detect_trade_type(ohlcv_data, direction, df_1d, df_4h, df_1h, env_4h.get("volatility", "normal") if env_4h else "normal", trade_1h.get("volatility", "normal") if trade_1h else "normal", env_1d.get("direction"), trade_1h.get("direction") if trade_1h else None)
    tt = c.trade_type
    c.cycle_label += f" [{tt.trend_mode}/{tt.entry_mode}]"

    atr_pct = 3.0
    if df_1d is not None and len(df_1d) >= 14:
        atr_val_raw = float(calc_atr(df_1d).iloc[-1])
        atr_pct = round((atr_val_raw / c.price) * 100, 2)
    atr_val = c.price * max(atr_pct, 1.0) / 100
    if tt.position_pct > 0 and atr_pct > 0:
        target_annual_vol = 0.12
        target_daily_vol = target_annual_vol / (252 ** 0.5)
        instrument_daily_vol = atr_pct / 100
        vol_capped_pct = min(tt.position_pct, target_daily_vol / max(instrument_daily_vol, 0.005) * 100)
        tt.position_pct = round(max(0.1, vol_capped_pct), 1)

    # Apply market state position multiplier (environment + trading layer)
    tt.position_pct = round(tt.position_pct * env_pos_mult, 1)
    tt.position_pct = max(0.1, tt.position_pct)

    tl = TradeLevels()
    if df_1h is not None and len(df_1h) >= 20:
        rsi_1h = round(float(calc_rsi(df_1h).dropna().iloc[-1]), 1)
        ema21_1h = float(calc_ema(df_1h, 21).iloc[-1])
    else:
        rsi_1h = 50; ema21_1h = c.price

    if direction == "long":
        if rsi_1h < 30:
            tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"1H RSI={rsi_1h} oversold, enter now"
        elif rsi_1h > 55:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"RSI={rsi_1h} elevated, wait for pullback to EMA21=${tl.entry_price:,.2f}"
        elif c.price > ema21_1h:
            dist = (c.price - ema21_1h) / ema21_1h * 100
            if dist < 2:
                tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"RSI={rsi_1h} OK, near EMA21 ({dist:.1f}%)"
            else:
                tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"Far from EMA21, wait to ${tl.entry_price:,.2f}"
        else:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"Below EMA21, wait to ${tl.entry_price:,.2f}"
    else:
        if rsi_1h > 70:
            tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"1H RSI={rsi_1h} overbought, enter now"
        elif rsi_1h < 45:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"RSI={rsi_1h} low, wait for rally to EMA21=${tl.entry_price:,.2f}"
        elif c.price < ema21_1h:
            dist = (ema21_1h - c.price) / ema21_1h * 100
            if dist < 2:
                tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"RSI={rsi_1h} OK, near EMA21 ({dist:.1f}%)"
            else:
                tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"Far from EMA21, wait to ${tl.entry_price:,.2f}"
        else:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"Above EMA21, wait to ${tl.entry_price:,.2f}"

    sr_result = None
    try:
        sr_result = detect_sr_zones_mtf(df_1d, df_4h, df_1h)
    except Exception:
        pass

    # === SL/TP/RR: structure-driven, 3-segment TP ===
    sl_candidates = []
    atr_caps = {"1H": 5.0, "4H": 8.0}
    for df_tf, tf_label in [(df_4h, "4H"), (df_1h, "1H")]:
        if df_tf is None or len(df_tf) < 30:
            continue
        sw = detect_swing_points(df_tf, lookback=8)
        buffer = max(0.01, atr_pct * 0.001)
        bar_limit = min(60, len(df_tf))
        recent_slice = slice(-bar_limit, None)
        tf_atr = float(calc_atr(df_tf).dropna().iloc[-1]) if len(calc_atr(df_tf).dropna()) > 0 else atr_val
        atr_cap = atr_caps.get(tf_label, 5.0)

        if direction == "long":
            low_vals = sw[sw["swing_low"]]["low"].values[recent_slice]
            hl_lows = []
            for i in range(len(low_vals) - 1):
                vc, vn = float(low_vals[i]), float(low_vals[i + 1])
                if vc < tl.entry_price and vn > vc:
                    hl_lows.append(vc)
            all_lows = [float(v) for v in low_vals if float(v) < tl.entry_price]
            candidates = hl_lows if hl_lows else all_lows
            if candidates:
                candidates.sort(reverse=True)
                for v in candidates:
                    dist = (tl.entry_price - v) / max(tf_atr, 0.0001)
                    if 0.5 <= dist <= atr_cap:
                        sl_price = round(v * (1 - buffer), 4)
                        sl_candidates.append((sl_price, dist, f"P1最近结构({tf_label})"))
                        break
        else:
            high_vals = sw[sw["swing_high"]]["high"].values[recent_slice]
            lh_highs = []
            for i in range(len(high_vals) - 1):
                vc, vn = float(high_vals[i]), float(high_vals[i + 1])
                if vc > tl.entry_price and vn < vc:
                    lh_highs.append(vc)
            all_highs = [float(v) for v in high_vals if float(v) > tl.entry_price]
            candidates = lh_highs if lh_highs else all_highs
            if candidates:
                candidates.sort()
                for v in candidates:
                    dist = (v - tl.entry_price) / max(tf_atr, 0.0001)
                    if 0.5 <= dist <= atr_cap:
                        sl_price = round(v * (1 + buffer), 4)
                        sl_candidates.append((sl_price, dist, f"P1最近结构({tf_label})"))
                        break

    for df_tf, tf_label, lookback in [(df_1h, "1H", 5), (df_4h, "4H", 5)]:
        if df_tf is None or len(df_tf) < 20:
            continue
        sw = detect_swing_points(df_tf, lookback=lookback)
        buffer = max(0.01, atr_pct * 0.001)
        if direction == "long":
            vals = sw[sw["swing_low"]]["low"].values[-15:]
            for v in vals:
                sl_price = round(v * (1 - buffer), 4)
                dist = (tl.entry_price - sl_price) / atr_val if atr_val > 0 else 0
                if 0.5 <= dist <= 2.0 and sl_price < tl.entry_price:
                    sl_candidates.append((sl_price, dist, f"{tf_label}摆动点${v:,.4f}"))
        else:
            vals = sw[sw["swing_high"]]["high"].values[-15:]
            for v in vals:
                sl_price = round(v * (1 + buffer), 4)
                dist = (sl_price - tl.entry_price) / atr_val if atr_val > 0 else 0
                if 0.5 <= dist <= 2.0 and sl_price > tl.entry_price:
                    sl_candidates.append((sl_price, dist, f"{tf_label}摆动点${v:,.4f}"))

    atr_sl = round(tl.entry_price - atr_val * 1.2, 4) if direction == "long" else round(tl.entry_price + atr_val * 1.2, 4)
    sl_candidates.append((atr_sl, 1.2, "1.2倍ATR回退"))

    bar_limits = {"1H": 120, "4H": 80, "1D": 40}
    tp2_candidates = []
    tp3_candidates = []

    for df_tf, tf_label in [(df_1h, "1H"), (df_4h, "4H"), (df_1d, "1D")]:
        if df_tf is None or len(df_tf) < 20:
            continue
        sw = detect_swing_points(df_tf, lookback=5)
        max_bars = bar_limits.get(tf_label, 60)
        recent_slice = slice(-min(max_bars, len(df_tf)), None)
        if direction == "long":
            vals = sw[sw["swing_high"]]["high"].values[recent_slice]
            for v in vals:
                vf = float(v)
                if vf <= tl.entry_price:
                    continue
                dist_atr = (vf - tl.entry_price) / max(atr_val, 0.0001)
                if 1.5 <= dist_atr <= 5.0:
                    tp2_candidates.append((round(vf, 4), f"{tf_label}前高${vf:,.4f}"))
                elif 5.0 < dist_atr <= 8.0:
                    tp3_candidates.append((round(vf, 4), f"{tf_label}远前高${vf:,.4f}"))
        else:
            vals = sw[sw["swing_low"]]["low"].values[recent_slice]
            for v in vals:
                vf = float(v)
                if vf >= tl.entry_price:
                    continue
                dist_atr = (tl.entry_price - vf) / max(atr_val, 0.0001)
                if 1.5 <= dist_atr <= 5.0:
                    tp2_candidates.append((round(vf, 4), f"{tf_label}前低${vf:,.4f}"))
                elif 5.0 < dist_atr <= 8.0:
                    tp3_candidates.append((round(vf, 4), f"{tf_label}远前低${vf:,.4f}"))

    if sr_result:
        target_zone = sr_result.get("target_resistance") if direction == "long" else sr_result.get("target_support")
        if target_zone:
            zone_tp = target_zone.lower if direction == "long" else target_zone.upper
            valid = (direction == "long" and zone_tp > tl.entry_price) or (direction == "short" and zone_tp < tl.entry_price)
            if valid:
                dist_atr = abs(zone_tp - tl.entry_price) / max(atr_val, 0.0001)
                if 1.5 <= dist_atr <= 5.0:
                    tfs = ','.join(target_zone.aligned_tfs[:2]) if target_zone.aligned_tfs else target_zone.timeframe
                    tp2_candidates.append((round(zone_tp, 4), f"S/R区域${zone_tp:,.4f}[{tfs}]"))

    seen2, seen3 = {}, {}
    for p, l in tp2_candidates:
        if p not in seen2: seen2[p] = l
    for p, l in tp3_candidates:
        if p not in seen3: seen3[p] = l
    tp2_candidates = [(p, seen2[p]) for p in sorted(seen2, reverse=(direction=="short"))]
    tp3_candidates = [(p, seen3[p]) for p in sorted(seen3, reverse=(direction=="short"))]

    best_sl = None
    best_rr = -1
    best_rationale = ""
    best_tp2 = None
    best_tp2_label = ""
    best_tp3 = None
    best_tp3_label = ""

    structural_sl = sl_candidates[0] if sl_candidates and 'structure' in sl_candidates[0][2] else None
    if structural_sl:
        sl_price, sl_dist, sl_rationale = structural_sl
        for tp2_price, tp2_label in tp2_candidates:
            risk = abs(tl.entry_price - sl_price)
            reward = abs(tp2_price - tl.entry_price)
            rr = reward / risk if risk > 0 else 0
            if rr >= 1.5:
                best_rr = rr
                best_sl = sl_price
                best_rationale = sl_rationale
                best_tp2 = tp2_price
                best_tp2_label = tp2_label
                break

    if best_sl is None and sl_candidates:
        for sl_price, sl_dist, sl_rationale in sl_candidates:
            for tp2_price, tp2_label in tp2_candidates:
                risk = abs(tl.entry_price - sl_price)
                reward = abs(tp2_price - tl.entry_price)
                rr = reward / risk if risk > 0 else 0
                if rr > best_rr:
                    best_rr = rr
                    best_sl = sl_price
                    best_rationale = sl_rationale
                    best_tp2 = tp2_price
                    best_tp2_label = tp2_label
                    best_tp3 = None
                    best_tp3_label = ""
                    for tp3_price, tp3_label in tp3_candidates:
                        if direction == "long" and tp3_price > best_tp2:
                            best_tp3 = tp3_price
                            best_tp3_label = tp3_label
                            break
                        elif direction == "short" and tp3_price < best_tp2:
                            best_tp3 = tp3_price
                            best_tp3_label = tp3_label
                            break

    if best_sl is None:
        c.ex_tags.append("RR_INSUFFICIENT")
        tl.stop_loss = round(c.price * 0.95, 4) if direction == "long" else round(c.price * 1.05, 4)
        tl.rr_tp2 = 0
    else:
        tl.stop_loss = round(best_sl, 4)
        tl.stop_rationale = f"{best_rationale} R:R={best_rr:.1f}"
        tl.rr_tp2 = round(best_rr, 2)

    if best_rr < 1.5 and "RR_INSUFFICIENT" not in c.ex_tags:
        c.ex_tags.append("RR_INSUFFICIENT")

    risk = abs(tl.entry_price - tl.stop_loss) if tl.stop_loss > 0 else atr_val

    tl.partial_tp_enabled = True
    tl.partial_tp1_ratio = 0.35
    tp1_price = round(tl.entry_price + risk * 1.5, 4) if direction == "long" else round(tl.entry_price - risk * 1.5, 4)
    tl.partial_tp1 = tp1_price
    tl.partial_tp1_rationale = f"固定1.5R止盈35%@${tp1_price:,.4f}"

    tl.partial_tp2_ratio = 0.50
    tl.partial_tp2 = best_tp2 if best_tp2 else (round(tl.entry_price + atr_val * 3, 4) if direction == "long" else round(tl.entry_price - atr_val * 3, 4))

    # Recalculate RR from actual stop + TP2 if fallback set rr_tp2=0
    if tl.rr_tp2 == 0 and tl.partial_tp2 is not None and tl.partial_tp2 > 0:
        risk = abs(tl.entry_price - tl.stop_loss)
        reward = abs(tl.partial_tp2 - tl.entry_price)
        if risk > 0:
            tl.rr_tp2 = round(reward / risk, 2)

    # Recalculate RR from actual stop + TP2 if fallback set rr_tp2=0
    if tl.rr_tp2 == 0 and tl.partial_tp2 is not None and tl.partial_tp2 > 0:
        risk = abs(tl.entry_price - tl.stop_loss)
        reward = abs(tl.partial_tp2 - tl.entry_price)
        if risk > 0:
            tl.rr_tp2 = round(reward / risk, 2)
    tl.partial_tp2_rationale = f"Structure 50% @ {best_tp2_label}" if best_tp2_label else "Structure 50%"

    tl.take_profit = best_tp3 if best_tp3 else (best_tp2 if best_tp2 else (round(tl.entry_price + atr_val * 5, 4) if direction == "long" else round(tl.entry_price - atr_val * 5, 4)))
    tl.target_rationale = best_tp3_label if best_tp3_label else f"Far target @ {best_tp2_label}" if best_tp2_label else "Far target"
    tl.trailing_stop_enabled = True
    tl.move_stop_to_entry = True

    if best_sl and risk > 0:
        sl_atr_mult = risk / max(atr_val, 0.0001)
        position_scalar = min(1.0, 1.5 / max(sl_atr_mult, 0.5))
        tt.position_pct = round(tt.position_pct * position_scalar, 1)

    c.trade_levels = tl

    # === SCORE ALL INDICATORS (tier-weighted) ===
    c.total = 0.0
    # Trend market tier mapping (B6->A, B4->B, B2->B, B3->C)
    trend_tier = {
        "A1_structure": "S", "A2_ema": "S", "A3_adx": "S", "C3_rr": "S",
        "C1_sr": "A", "A4_mtf": "A", "B6_ema": "A",
        "C2_distance": "B", "B1_rsi_slope": "B", "B5_wick": "B", "B4_volume": "B", "B2_extreme": "B",
        "D2_vol": "C", "B3_macd": "C", "D3_corr": "C", "E1_funding": "C", "E2_btc": "C", "E3_fg": "C",
    }

    # S-tier (x2.5)
    s_a1, r_a1 = _score_trend_structure(df_1d, df_4h)
    c.details.append(_detail("A1_structure", "struct+EMA", "S", s_a1, 12, r_a1))
    c.total += s_a1 * TREND_WEIGHTS[trend_tier["A1_structure"]]

    s_a2, r_a2 = _score_trend_ema(df_1d, df_4h)
    c.details.append(_detail("A2_ema", "EMA alignment", "S", s_a2, 10, r_a2))
    c.total += s_a2 * TREND_WEIGHTS[trend_tier["A2_ema"]]

    s_a3, r_a3 = _score_trend_adx(df_1d)
    c.details.append(_detail("A3_adx", "ADX", "S", s_a3, 8, r_a3))
    c.total += s_a3 * TREND_WEIGHTS[trend_tier["A3_adx"]]

    s_c3, r_c3 = _score_position_rr_v81(tl.rr_tp2)
    c.details.append(_detail("C3_rr", "R:R", "S", s_c3, 7, r_c3))
    c.total += s_c3 * TREND_WEIGHTS[trend_tier["C3_rr"]]

    # A-tier (x2.0)
    s_a4, r_a4 = _score_trend_mtf_consistency(ohlcv_data, direction)
    c.details.append(_detail("A4_mtf", "MTF consistency", "A", s_a4, 5, r_a4))
    c.total += s_a4 * TREND_WEIGHTS[trend_tier["A4_mtf"]]

    s_b2, r_b2 = _score_momentum_extreme(ohlcv_data, direction)
    c.details.append(_detail("B2_extreme", "RSI extreme", "B", s_b2, 7, r_b2))
    c.total += s_b2 * TREND_WEIGHTS[trend_tier["B2_extreme"]]

    s_c1, r_c1 = _score_position_sr(sr_result, c.price, direction)
    c.details.append(_detail("C1_sr", "S/R quality", "A", s_c1, 8, r_c1))
    c.total += s_c1 * TREND_WEIGHTS[trend_tier["C1_sr"]]

    # B-tier (x1.0)
    s_b1, r_b1 = _score_momentum_rsi(ohlcv_data, direction)
    c.details.append(_detail("B1_rsi_slope", "RSI slope", "B", s_b1, 8, r_b1))
    c.total += s_b1 * TREND_WEIGHTS[trend_tier["B1_rsi_slope"]]

    s_b3, r_b3 = _score_momentum_macd(ohlcv_data, direction)
    c.details.append(_detail("B3_macd", "MACD", "C", s_b3, 6, r_b3))
    c.total += s_b3 * TREND_WEIGHTS[trend_tier["B3_macd"]]

    s_c2, r_c2 = _score_position_distance(sr_result, c.price, direction)
    c.details.append(_detail("C2_distance", "Distance to S/R", "B", s_c2, 5, r_c2))
    c.total += s_c2 * TREND_WEIGHTS[trend_tier["C2_distance"]]

    s_wick, r_wick = score_wick_quality(ohlcv_data, direction, sr_result)
    c.details.append(_detail("B5_wick", "Wick quality", "B", s_wick, 8, r_wick))
    c.total += s_wick * TREND_WEIGHTS[trend_tier["B5_wick"]]

    s_ema_b, r_ema_b = score_ema_bounce(ohlcv_data, direction, tl.entry_price)
    c.details.append(_detail("B6_ema", "EMA bounce", "A", s_ema_b, 8, r_ema_b))
    c.total += s_ema_b * TREND_WEIGHTS[trend_tier["B6_ema"]]

    # C-tier (x0.5)
    s_b4, r_b4 = _score_momentum_volume(df_1d, symbol, direction)
    c.details.append(_detail("B4_volume", "Volume", "B", s_b4, 4, r_b4))
    c.total += s_b4 * TREND_WEIGHTS[trend_tier["B4_volume"]]

    s_d2, r_d2 = _score_risk_volatility(atr_pct)
    c.details.append(_detail("D2_vol", "Volatility", "C", s_d2, 4, r_d2))
    c.total += s_d2 * TREND_WEIGHTS[trend_tier["D2_vol"]]

    c.details.append(_detail("D3_corr", "Correlation", "C", 3, 3, "正常(简化评估)"))
    c.total += 3 * TREND_WEIGHTS[trend_tier["D3_corr"]]

    funding_rate = None
    if c.asset_type == "crypto":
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
    c.total += s_e1 * TREND_WEIGHTS[trend_tier["E1_funding"]]

    s_e2, r_e2 = _score_context_btc(btc_change, direction)
    c.details.append(_detail("E2_btc", "BTC correlation", "C", s_e2, 2, r_e2))
    c.total += s_e2 * TREND_WEIGHTS[trend_tier["E2_btc"]]

    s_e3, r_e3 = _score_context_fear_greed(fg)
    c.details.append(_detail("E3_fg", "Fear & Greed", "C", s_e3, 1, r_e3))
    c.total += s_e3 * TREND_WEIGHTS[trend_tier["E3_fg"]]


    c.total = round(c.total, 1)

    c.total = round(c.total, 1)

    raw_adx = 0
    if df_1d is not None and len(df_1d) >= 30:
        raw_adx = float(calc_adx(df_1d).iloc[-1])

    # === EX Hard Gates (deduped) ===
    # R:R threshold differentiated by trade-type trend alignment
    rr_threshold = 1.5  # fallback
    if tt and tt.trend_mode:
        if tt.trend_mode == "shun_da_shun_xiao":
            rr_threshold = 1.2
        elif tt.trend_mode == "shun_da_ni_xiao":
            rr_threshold = 1.5
        elif tt.trend_mode == "shun_xiao_ni_da":
            rr_threshold = 2.0
        else:  # ni_da_ni_xiao
            rr_threshold = 2.5
    if tl.rr_tp2 < rr_threshold and "RR_INSUFFICIENT" not in c.ex_tags:
        c.ex_tags.append("RR_INSUFFICIENT")
    # Volatility threshold differentiated by asset type
    vol_threshold = 10 if c.asset_type == "crypto" else 7
    if atr_pct > vol_threshold:
        if "EXTREME_VOLATILITY" not in c.ex_tags: c.ex_tags.append("EXTREME_VOLATILITY")
    if funding_rate and abs(funding_rate) > 0.001:
        if "EXTREME_FUNDING" not in c.ex_tags: c.ex_tags.append("EXTREME_FUNDING")
    if raw_adx > 0 and (raw_adx < 12 or raw_adx > 70):
        if "EXTREME_ADX" not in c.ex_tags: c.ex_tags.append("EXTREME_ADX")

    # RSI extreme on daily TF
    if df_1d is not None and len(df_1d) >= 14:
        try:
            rsi_daily = float(calc_rsi(df_1d, 14).dropna().iloc[-1])
            if rsi_daily < 15 or rsi_daily > 85:
                if "EXTREME_RSI" not in c.ex_tags: c.ex_tags.append("EXTREME_RSI")
        except Exception:
            pass

    c.trade_type.risk_grade = _compute_final_grade(c.total)
    c.cycle_label += f" ({c.trade_type.risk_grade})"

    if atr_pct > 7:
        if "EXTREME_VOL" not in c.risk_tags:
            c.risk_tags.append("EXTREME_VOL")
    # Market state based risk tags (from environment layer)
    quad = env_state.get("quadrant", "")
    if "range" in quad:
        if "RANGING" not in c.risk_tags:
            c.risk_tags.append("RANGING")
    if "high_vol" in quad:
        if "HIGH_VOL" not in c.risk_tags:
            c.risk_tags.append("HIGH_VOL")
    if env_state.get("confidence", 0) <= 1:
        if "LOW_CONFIDENCE" not in c.risk_tags:
            c.risk_tags.append("LOW_CONFIDENCE")
    if trade_1h and trade_1h.get("direction") != "wait" and trade_1h.get("direction") != direction:
        if "TF_CONFLICT" not in c.risk_tags:
            c.risk_tags.append("TF_CONFLICT")
    if s_c3 < 2:
        if "POOR_RR" not in c.risk_tags:
            c.risk_tags.append("POOR_RR")
    if s_a4 < 1:
        c.risk_tags.append("MTF_CONFLICT")
    if tt.risk_grade == "EXCLUDED":
        c.risk_tags.append("EXCLUDED")

    c.trade_logic = _generate_trade_logic(c, ohlcv_data)
    c.bear_case = _generate_bear_case(c)
    c.invalidation = _generate_invalidation(c, atr_pct)

    return c


def _resolve_env_direction(env_1d, env_4h):
    """Resolve direction from 1d + 4h environment layer.
    
    Rules:
    - 1d has direction + 4h agrees -> normal
    - 1d has direction + 4h opposite -> 1d wins, position x0.7, DISAGREEMENT tag
    - 1d has direction + 4h wait -> normal
    - 1d wait + 4h has direction -> use 4h, position x0.5, SHORT_TERM tag
    - Both wait -> NO_DIRECTION
    
    Returns: (direction, env_state_dict, risk_tags_list)
    """
    d1 = env_1d["direction"]
    d4 = env_4h["direction"] if env_4h else "wait"
    tags = []
    
    env_state = {
        "position_mult": env_1d["position_mult"],
        "quadrant": env_1d["quadrant"],
        "confidence": env_1d["confidence"],
    }
    
    if d1 != "wait":
        if d4 == d1:
            # Agreement: use 1d as-is
            pass
        elif d4 == "wait":
            # 1d has signal, 4h no signal: use 1d
            pass
        else:
            # Disagreement: 1d wins but discount
            env_state["position_mult"] *= 0.7
            tags.append("DISAGREEMENT")
        return d1, env_state, tags
    
    # 1d is wait
    if d4 != "wait":
        # Use 4h as short-term fallback
        env_state["position_mult"] = env_4h["position_mult"] * 0.5
        env_state["quadrant"] = env_4h["quadrant"]
        env_state["confidence"] = max(0, env_4h["confidence"] - 1)
        tags.append("SHORT_TERM")
        return d4, env_state, tags
    
    # Both wait
    return "wait", env_state, tags



def check_portfolio_risk(results, total_nav=10000):
    if not results:
        return results
    n_longs = sum(1 for r in results if r.direction == "long")
    n_shorts = sum(1 for r in results if r.direction == "short")
    total = n_longs + n_shorts
    long_pct = n_longs / total * 100 if total > 0 else 0
    if long_pct > 80:
        for r in results:
            if "LONG_BIAS" not in r.risk_tags:
                r.risk_tags.append("LONG_BIAS")
    elif long_pct < 20:
        for r in results:
            if "SHORT_BIAS" not in r.risk_tags:
                r.risk_tags.append("SHORT_BIAS")
    sorted_by_pos = sorted(results, key=lambda r: r.trade_type.position_pct if r.trade_type else 0, reverse=True)
    top3_pct = sum(r.trade_type.position_pct for r in sorted_by_pos[:3] if r.trade_type)
    if top3_pct > 30:
        for r in sorted_by_pos[:3]:
            if "CONCENTRATION" not in r.risk_tags:
                r.risk_tags.append("CONCENTRATION")
    if n_longs >= 8:
        for r in results:
            if r.direction == "long":
                if "CORR_RISK" not in r.risk_tags:
                    r.risk_tags.append("CORR_RISK")
                if r.trade_type and r.trade_type.position_pct > 0.5:
                    r.trade_type.position_pct = round(r.trade_type.position_pct * 0.6, 1)
    if n_shorts >= 8:
        for r in results:
            if r.direction == "short":
                if "CORR_RISK" not in r.risk_tags:
                    r.risk_tags.append("CORR_RISK")
                if r.trade_type and r.trade_type.position_pct > 0.5:
                    r.trade_type.position_pct = round(r.trade_type.position_pct * 0.6, 1)
    return results


def run_screening(crypto_data, stock_data, prices, config):
    all_symbols = {**crypto_data, **stock_data}
    results = []
    btc_p = prices.get("BTC", {})
    btc_change = btc_p.get("change_24h", 0)
    fg = 50
    for sym, tf_data in all_symbols.items():
        if not tf_data:
            continue
        at = "stock" if sym in stock_data else "crypto"
        sc = score_symbol(sym, at, tf_data, prices, btc_change, fg)
        if sc is None:
            continue
        results.append(sc)
    results.sort(key=lambda x: x.total, reverse=True)
    results = check_portfolio_risk(results)
    return results