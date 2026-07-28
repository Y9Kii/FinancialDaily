"""Main scoring orchestrator: score_symbol() and run_screening()."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.modules.opportunities.scoring.shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, CAT, TOTAL, _detail, _compute_final_grade, _detect_trade_type
from backend.modules.opportunities.scoring.trend import _score_trend_structure, _score_trend_ema, _score_trend_adx, _score_trend_mtf_consistency
from backend.modules.opportunities.scoring.momentum import _score_momentum_rsi, _score_momentum_extreme, _score_momentum_macd, _score_momentum_volume
from backend.modules.opportunities.scoring.position import _score_position_sr, _score_position_distance, _score_position_rr_v81
from backend.modules.opportunities.scoring.risk import _score_risk_stop, _score_risk_volatility, _score_risk_correlation
from backend.modules.opportunities.scoring.context import _score_context_funding, _score_context_btc, _score_context_fear_greed
from backend.modules.opportunities.scoring.narratives import _generate_trade_logic, _generate_bear_case, _generate_invalidation, _clean_rationale, _extract_number
from backend.modules.opportunities.scoring.sl_tp import _detect_effective_ema, _ema_alignment_score, _structure_sequence_score
from backend.modules.opportunities.indicators import (
    detect_swing_points, calc_atr, calc_ema, calc_rsi,
    check_market_structure, check_ema_alignment, detect_divergence,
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
        return None  # skip penny/zero-price symbols

    df_1d = ohlcv_data.get("1d")
    df_4h = ohlcv_data.get("4h")
    df_1h = ohlcv_data.get("1h")

    if df_1d is None or len(df_1d) < 20:
        return None

    # Determine direction from structure
    struct = check_market_structure(df_1d, lookback=5)
    ema_dir = check_ema_alignment(df_1d) if len(df_1d) >= 55 else "neutral"
    sd = struct["direction"]

    if sd == "bullish" or ema_dir == "bullish":
        direction = "long"
    elif sd == "bearish" or ema_dir == "bearish":
        direction = "short"
    else:
        direction = "wait"

    if direction == "wait":
        c.direction = "wait"
        c.risk_tags.append("NO_DIRECTION")
        c.total = 0
        return c

    c.direction = direction
    c.cycle_label = f"struct: {sd} | EMA: {ema_dir}"
    # Detect regime per timeframe
    regime_1d = detect_regime(df_1d) if df_1d is not None else {"regime": "unknown"}
    regime_4h = detect_regime(df_4h) if df_4h is not None else {"regime": "unknown"}
    regime_1h = detect_regime(df_1h) if df_1h is not None else {"regime": "unknown"}
    c.cycle_label += f" [{regime_1d.get('regime','?')}/{regime_4h.get('regime','?')}/{regime_1h.get('regime','?')}]"
    c.regime_1d = regime_1d.get("regime", "?")
    c.regime_4h = regime_4h.get("regime", "?")
    c.regime_1h = regime_1h.get("regime", "?")

    # Detect trade type
    c.trade_type = _detect_trade_type(ohlcv_data, direction, df_1d, df_4h, df_1h)
    tt = c.trade_type
    c.cycle_label += f" [{tt.trend_mode}/{tt.entry_mode}] ({tt.risk_grade})"

    # Compute ATR
    atr_pct = 3.0
    if df_1d is not None and len(df_1d) >= 14:
        atr_val_raw = float(calc_atr(df_1d).iloc[-1])
        atr_pct = round((atr_val_raw / c.price) * 100, 2)
    atr_val = c.price * max(atr_pct, 1.0) / 100
    # F6: Volatility-targeted position sizing
    # Target: 12% annualized portfolio vol → daily vol target ≈ 0.75%
    # position = target_daily_vol / instrument_daily_vol
    if tt.position_pct > 0 and atr_pct > 0:
        target_annual_vol = 0.12  # 12% target
        target_daily_vol = target_annual_vol / (252 ** 0.5)  # ≈ 0.0076
        instrument_daily_vol = atr_pct / 100
        vol_capped_pct = min(tt.position_pct, target_daily_vol / max(instrument_daily_vol, 0.005) * 100)
        tt.position_pct = round(max(0.1, vol_capped_pct), 1)

    # Compute trade levels
    tl = TradeLevels()
    if df_1h is not None and len(df_1h) >= 20:
        rsi_1h = round(float(calc_rsi(df_1h).dropna().iloc[-1]), 1)
        ema21_1h = float(calc_ema(df_1h, 21).iloc[-1])
    else:
        rsi_1h = 50; ema21_1h = c.price

    # Entry - with RSI-aware optimization
    if direction == "long":
        if rsi_1h < 30:
            tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"1H RSI={rsi_1h} ???????"
        elif rsi_1h > 55:
            # RSI elevated: wait for pullback
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"RSI={rsi_1h} ???????? EMA21=${tl.entry_price:,.2f}"
        elif c.price > ema21_1h:
            dist = (c.price - ema21_1h) / ema21_1h * 100
            if dist < 2:
                tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"RSI={rsi_1h} ?????? EMA21 ?? {dist:.1f}%"
            else:
                tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"????? ${tl.entry_price:,.2f}"
        else:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"???? ${tl.entry_price:,.2f}"
    else:
        if rsi_1h > 70:
            tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"1H RSI={rsi_1h} ???????"
        elif rsi_1h < 45:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"RSI={rsi_1h} ???????? EMA21=${tl.entry_price:,.2f}"
        elif c.price < ema21_1h:
            dist = (ema21_1h - c.price) / ema21_1h * 100
            if dist < 2:
                tl.entry_price = c.price; tl.entry_cycle = "1H"; tl.entry_rationale = f"RSI={rsi_1h} ?????? EMA21 ?? {dist:.1f}%"
            else:
                tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"????? ${tl.entry_price:,.2f}"
        else:
            tl.entry_price = round(ema21_1h, 2); tl.entry_cycle = "Wait"; tl.entry_rationale = f"???? ${tl.entry_price:,.2f}"

    # Pre-compute MTF zones once for C1/C2/stop/target
    sr_result = None
    try:
        from backend.modules.opportunities.sr_zones import detect_sr_zones_mtf
        sr_result = detect_sr_zones_mtf(df_1d, df_4h, df_1h)
    except Exception:
        pass

    # === SL/TP/RR v8.1: structure-driven, 3-segment TP, hard RR gate ===
    risk_unit = atr_val * 1.0  # 1R = 1x ATR as reference unit

    # ---- SL Selection (4 priorities) ----
    sl_candidates = []

    # Priority 1: Nearest effective structural level (closest LH/HL swing point)
    # For shorts: nearest swing HIGH that was a Lower High (respected resistance)
    # For longs: nearest swing LOW that was a Higher Low (respected support)
    atr_caps = {"1H": 5.0, "4H": 8.0}
    for df_tf, tf_label in [(df_4h, "4H"), (df_1h, "1H")]:
        if df_tf is None or len(df_tf) < 30:
            continue
        sw = detect_swing_points(df_tf, lookback=8)
        buffer = max(0.01, atr_pct * 0.001)
        bar_limit = min(60, len(df_tf))
        recent_slice = slice(-bar_limit, None)
        from backend.modules.opportunities.indicators import calc_atr as _catr
        tf_atr = float(_catr(df_tf).dropna().iloc[-1]) if len(_catr(df_tf).dropna()) > 0 else atr_val
        atr_cap = atr_caps.get(tf_label, 5.0)

        if direction == "long":
            low_vals = sw[sw["swing_low"]]["low"].values[recent_slice]
            # Collect HL lows (respected support): this low < entry AND next low is higher
            hl_lows = []
            for i in range(len(low_vals) - 1):
                vc, vn = float(low_vals[i]), float(low_vals[i + 1])
                if vc < tl.entry_price and vn > vc:
                    hl_lows.append(vc)
            # Also collect any low that at least has one higher low after it (weak HL)
            all_lows = [float(v) for v in low_vals if float(v) < tl.entry_price]
            # Pick closest to entry from HL lows, fallback to closest overall
            candidates = hl_lows if hl_lows else all_lows
            if candidates:
                candidates.sort(reverse=True)  # closest to entry first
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
                candidates.sort()  # closest to entry first
                for v in candidates:
                    dist = (v - tl.entry_price) / max(tf_atr, 0.0001)
                    if 0.5 <= dist <= atr_cap:
                        sl_price = round(v * (1 + buffer), 4)
                        sl_candidates.append((sl_price, dist, f"P1最近结构({tf_label})"))
                        break

    # Priority 2-3: Swing points from 1H/4H, prefer recently tested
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
                    sl_candidates.append((sl_price, dist, f"{tf_label} swing ${v:,.4f}"))
        else:
            vals = sw[sw["swing_high"]]["high"].values[-15:]
            for v in vals:
                sl_price = round(v * (1 + buffer), 4)
                dist = (sl_price - tl.entry_price) / atr_val if atr_val > 0 else 0
                if 0.5 <= dist <= 2.0 and sl_price > tl.entry_price:
                    sl_candidates.append((sl_price, dist, f"{tf_label} swing ${v:,.4f}"))

    # Priority 4: ATR fallback
    atr_sl = round(tl.entry_price - atr_val * 1.2, 4) if direction == "long" else round(tl.entry_price + atr_val * 1.2, 4)
    sl_candidates.append((atr_sl, 1.2, "1.2倍 ATR"))

    # ---- TP candidates: near (TP2) and far (TP3) from swing points ----
    bar_limits = {"1H": 120, "4H": 80, "1D": 40}
    tp2_candidates = []  # near structural (1.5-5x ATR)
    tp3_candidates = []  # far structural (5-8x ATR)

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
                    tp2_candidates.append((round(vf, 4), f"{tf_label}前高 ${vf:,.4f}"))
                elif 5.0 < dist_atr <= 8.0:
                    tp3_candidates.append((round(vf, 4), f"{tf_label}远前高 ${vf:,.4f}"))
        else:
            vals = sw[sw["swing_low"]]["low"].values[recent_slice]
            for v in vals:
                vf = float(v)
                if vf >= tl.entry_price:
                    continue
                dist_atr = (tl.entry_price - vf) / max(atr_val, 0.0001)
                if 1.5 <= dist_atr <= 5.0:
                    tp2_candidates.append((round(vf, 4), f"{tf_label}前低 ${vf:,.4f}"))
                elif 5.0 < dist_atr <= 8.0:
                    tp3_candidates.append((round(vf, 4), f"{tf_label}远前低 ${vf:,.4f}"))

    # Bonus: S/R zones as extra TP2 candidates
    if sr_result:
        target_zone = sr_result.get("target_resistance") if direction == "long" else sr_result.get("target_support")
        if target_zone:
            zone_tp = target_zone.lower if direction == "long" else target_zone.upper
            valid = (direction == "long" and zone_tp > tl.entry_price) or (direction == "short" and zone_tp < tl.entry_price)
            if valid:
                dist_atr = abs(zone_tp - tl.entry_price) / max(atr_val, 0.0001)
                if 1.5 <= dist_atr <= 5.0:
                    tfs = ','.join(target_zone.aligned_tfs[:2]) if target_zone.aligned_tfs else target_zone.timeframe
                    tp2_candidates.append((round(zone_tp, 4), f"对手区 ${zone_tp:,.4f} [{tfs}]"))

    # Deduplicate
    seen2, seen3 = {}, {}
    for p, l in tp2_candidates:
        if p not in seen2: seen2[p] = l
    for p, l in tp3_candidates:
        if p not in seen3: seen3[p] = l
    tp2_candidates = [(p, seen2[p]) for p in sorted(seen2, reverse=(direction=="short"))]
    tp3_candidates = [(p, seen3[p]) for p in sorted(seen3, reverse=(direction=="short"))]

    # ---- Hard RR gate: pair SL x TP2, pick best RR ----
    best_sl = None
    best_rr = -1
    best_rationale = ""
    best_tp2 = None
    best_tp2_label = ""
    best_tp3 = None
    best_tp3_label = ""

    # P1 (structural) has priority over P2-P4 (tight)
    # If structural stop exists and RR >= 1.5 with some TP2, use it
    structural_sl = sl_candidates[0] if sl_candidates and '结构' in sl_candidates[0][2] else None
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
                break  # structural stop found a valid TP2, commit to it
    if best_sl is None:
        c.direction = "wait"
        c.risk_tags.append("POOR_RR")
        c.total = 0
        return c

    # (P2-P4 kept for symbols where P1 finds no trend start at all)
    if False:  # disabled: no fallback
        pass
    if best_sl is None:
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

    if best_rr < 1.5:
        c.direction = "wait"
        c.risk_tags.append("POOR_RR")
        c.total = 0
        return c
        return c

    tl.stop_loss = round(best_sl, 4)
    tl.stop_rationale = f"{best_rationale} R:R={best_rr:.1f}"
    tl.rr_tp2 = round(best_rr, 2)
    risk = abs(tl.entry_price - tl.stop_loss)

    tl.partial_tp2 = best_tp2
    tl.partial_tp2_rationale = f"止盈50% @ {best_tp2_label}"

    # ---- Three-segment TP v8.2 ----
    # TP1: 35% at fixed 1.5R
    tl.partial_tp_enabled = True
    tl.partial_tp1_ratio = 0.35
    tp1_price = round(tl.entry_price + risk * 1.5, 4) if direction == "long" else round(tl.entry_price - risk * 1.5, 4)
    tl.partial_tp1 = tp1_price
    tl.partial_tp1_rationale = f"固定1.5R 止盈35% @ ${tp1_price:,.4f}"

    # TP2: 50% at best structural target
    tl.partial_tp2_ratio = 0.50
    tl.partial_tp2 = best_tp2
    tl.partial_tp2_rationale = f"结构止盈50% @ {best_tp2_label}"

    # TP3: 15% at far structural target (aspirational)
    tl.take_profit = best_tp3 if best_tp3 else best_tp2
    tl.target_rationale = best_tp3_label if best_tp3_label else f"远目标 @ {best_tp2_label}"
    tl.trailing_stop_enabled = True

    # Move stop to breakeven after TP1 hits
    tl.move_stop_to_entry = True

    # Position sizing
    sl_atr_mult = risk / max(atr_val, 0.0001)
    position_scalar = min(1.0, 1.5 / max(sl_atr_mult, 0.5))
    tt.position_pct = round(tt.position_pct * position_scalar, 1)

    c.trade_levels = tl

    # ---- SCORE ALL INDICATORS ---- ----
    # A: Trend (35)
    s_a1, r_a1 = _score_trend_structure(df_1d, df_4h)
    c.details.append(_detail("A1_structure", "struct+EMA", "trend", s_a1, 12, r_a1))
    s_a2, r_a2 = _score_trend_ema(df_1d, df_4h)
    c.details.append(_detail("A2_ema", "EMA alignment", "trend", s_a2, 10, r_a2))
    s_a3, r_a3 = _score_trend_adx(df_1d)
    c.details.append(_detail("A3_adx", "ADX", "trend", s_a3, 8, r_a3))
    s_a4, r_a4 = _score_trend_mtf_consistency(ohlcv_data, direction)
    c.details.append(_detail("A4_mtf", "MTF consistency", "trend", s_a4, 5, r_a4))

    # B: Momentum (25)
    s_b1, r_b1 = _score_momentum_rsi(ohlcv_data, direction)
    c.details.append(_detail("B1_rsi_slope", "RSI slope", "momentum", s_b1, 8, r_b1))
    rsi_headwind_penalty = 0
    s_b2, r_b2 = _score_momentum_extreme(ohlcv_data, direction)
    c.details.append(_detail("B2_extreme", "RSI extreme", "momentum", s_b2, 7, r_b2))
    # RSI headwind check: elevated RSI is resistance for longs, support for shorts
    rsi_headwind_penalty = 0
    if df_1h is not None and len(df_1h) >= 20:
        rsi_1h_val = round(float(calc_rsi(df_1h).dropna().iloc[-1]), 1)
        if direction == "long" and rsi_1h_val > 55:
            rsi_headwind_penalty = 3
            c.details.append(_detail("B2b_headwind", "RSI headwind", "momentum", 0, 3, f"1H RSI={rsi_1h_val} elevated, entering long faces resistance (-{rsi_headwind_penalty})"))
        elif direction == "short" and rsi_1h_val < 45:
            rsi_headwind_penalty = 3
            c.details.append(_detail("B2b_headwind", "RSI headwind", "momentum", 0, 3, f"1H RSI={rsi_1h_val} low, entering short faces support (-{rsi_headwind_penalty})"))
        else:
            c.details.append(_detail("B2b_headwind", "RSI headwind", "momentum", 3, 3, f"1H RSI={rsi_1h_val} favorable for {direction}"))
# RSI headwind penalty applied after total_raw calc
    s_b3, r_b3 = _score_momentum_macd(ohlcv_data, direction)
    c.details.append(_detail("B3_macd", "MACD", "momentum", s_b3, 6, r_b3))
    s_b4, r_b4 = _score_momentum_volume(df_1d, symbol, direction)
    c.details.append(_detail("B4_volume", "Volume", "momentum", s_b4, 4, r_b4))

    # C: Position (20)
    s_c1, r_c1 = _score_position_sr(sr_result, c.price, direction)
    c.details.append(_detail("C1_sr", "S/R quality", "position", s_c1, 8, r_c1))
    s_c2, r_c2 = _score_position_distance(sr_result, c.price, direction)
    c.details.append(_detail("C2_distance", "Distance to S/R", "position", s_c2, 5, r_c2))
    s_c3, r_c3 = _score_position_rr_v81(tl.rr_tp2)
    c.details.append(_detail("C3_rr", "R:R", "position", s_c3, 7, r_c3))
    s_d1, r_d1 = _score_risk_stop(df_4h, direction, tl.entry_price, tl.stop_loss)
    c.details.append(_detail("D1_stop", "Stop validity", "risk", s_d1, 8, r_d1))
    s_d2, r_d2 = _score_risk_volatility(atr_pct)
    c.details.append(_detail("D2_vol", "Volatility", "risk", s_d2, 4, r_d2))
    # Simplified correlation: check asset_type concentration
    same_type_count = 0  # would need context of other picks; default to OK
    c.details.append(_detail("D3_corr", "Correlation", "risk", 3, 3, "OK (simplified)"))

    # E: Context (5)
    # F4: Try to fetch actual funding rate for crypto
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
    c.details.append(_detail("E1_funding", "Funding rate", "context", s_e1, 2, r_e1))
    s_e2, r_e2 = _score_context_btc(btc_change, direction)
    c.details.append(_detail("E2_btc", "BTC correlation", "context", s_e2, 2, r_e2))
    s_e3, r_e3 = _score_context_fear_greed(fg)
    c.details.append(_detail("E3_fg", "Fear & Greed", "context", s_e3, 1, r_e3))

    # Compute total raw score
    c.total_raw = round(sum(d.score_0_100 for d in c.details), 1)
    
    # Apply penalties (must be after total_raw calc)
    if rsi_headwind_penalty > 0:
        c.total_raw = max(0, c.total_raw - rsi_headwind_penalty)
    if "POOR_RR" in c.risk_tags:
        c.total_raw = max(0, c.total_raw - 10)

    # Apply trade type coefficients
    trend_coef = {"shun_da_ni_xiao": 1.1, "shun_da_shun_xiao": 1.0, "shun_xiao_ni_da": 0.7, "ni_da_ni_xiao": 0.4}
    tc = trend_coef.get(tt.trend_mode, 1.0)
    c.total = round(c.total_raw * tc * tt.entry_coefficient, 1)
    
    # Override risk_grade with score-informed grade
    base_grade = tt.risk_grade
    tt.risk_grade = _compute_final_grade(c.total, base_grade)
    c.cycle_label = c.cycle_label.replace(f" ({base_grade})", f" ({tt.risk_grade})")

    # Soft gates: risk tags
    if atr_pct > 7:
        c.risk_tags.append("EXTREME_VOL")
    # Regime-based risk tags
    if regime_1h.get("regime") == "ranging":
        if "RANGING" not in c.risk_tags:
            c.risk_tags.append("RANGING")
    if regime_4h.get("regime") == "ranging":
        if "RANGING" not in c.risk_tags:
            c.risk_tags.append("RANGING")
            c.risk_tags.append("RANGE_4H")  # specific: big TF is ranging
    if s_c3 < 2:
        c.risk_tags.append("POOR_RR")
    if s_a4 < 1:
        c.risk_tags.append("MTF_CONFLICT")
    if tt.risk_grade == "EXCLUDED":
        c.risk_tags.append("EXCLUDED")
    
    # Generate trade plan texts
    c.trade_logic = _generate_trade_logic(c, ohlcv_data)
    c.bear_case = _generate_bear_case(c)
    c.invalidation = _generate_invalidation(c, atr_pct)
    
    return c


def check_portfolio_risk(results, total_nav=10000):
    """Portfolio-level risk check per risk-management-review Step 5.
    Appends concentration warnings to the risk_tags of each pick.
    """
    if not results:
        return results
    
    n_longs = sum(1 for r in results if r.direction == "long")
    n_shorts = sum(1 for r in results if r.direction == "short")
    total = n_longs + n_shorts
    
    # Net exposure bias
    long_pct = n_longs / total * 100 if total > 0 else 0
    if long_pct > 80:
        for r in results:
            if "LONG_BIAS" not in r.risk_tags:
                r.risk_tags.append("LONG_BIAS")
    elif long_pct < 20:
        for r in results:
            if "SHORT_BIAS" not in r.risk_tags:
                r.risk_tags.append("SHORT_BIAS")
    
    # Top-3 concentration (if using recommended position sizes)
    sorted_by_pos = sorted(results, key=lambda r: r.trade_type.position_pct if r.trade_type else 0, reverse=True)
    top3_pct = sum(r.trade_type.position_pct for r in sorted_by_pos[:3] if r.trade_type)
    if top3_pct > 30:
        for r in sorted_by_pos[:3]:
            if "CONCENTRATION" not in r.risk_tags:
                r.risk_tags.append("CONCENTRATION")
    
    # Correlation discount: same-direction picks share risk
    if n_longs >= 8:
        for r in results:
            if r.direction == "long":
                if "CORR_RISK" not in r.risk_tags:
                    r.risk_tags.append("CORR_RISK")
                # Reduce position for correlated picks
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


# Update RISK_TAG_CN in format.ts via this comment (will be done in frontend)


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
        # Keep all results - even zero scores (they have risk tags)
        results.append(sc)

    results.sort(key=lambda x: x.total, reverse=True)
    results = check_portfolio_risk(results)
    return results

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
