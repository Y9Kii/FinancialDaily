"""Position scoring indicators (C1-C3, max 20)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.sr_zones import detect_sr_zones_mtf

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_position_sr(sr_result, price, direction):
    """C1: S/R quality v9.0 - multi-TF zones with width, alignment, strength (0-8)"""
    if sr_result is None:
        return 2, "数据不足，无法构建支阻区域"
    zone = sr_result.get("nearest_support") if direction == "long" else sr_result.get("nearest_resistance")
    if zone is None:
        return 1, "当前价格附近未形成有效支阻区域"

    n = zone.valid_tests
    b = zone.breaks
    tfs = ",".join(zone.aligned_tfs) if zone.aligned_tfs else zone.timeframe

    # Flipped zones: reduced base but can still earn bonuses
    if zone.flipped_from:
        base = 3.5 if n >= 3 and b == 0 else (3.0 if n >= 2 and b <= 1 else 2.5)
    else:
        if n >= 3 and b == 0:
            base = 7.0
        elif n >= 2 and b <= 1:
            base = 5.5
        elif n >= 1 and b == 0:
            base = 3.5
        elif n >= 1:
            base = 2.0
        else:
            base = 1.0

    bonus = 0
    bonus_tags = []

    # 1. Multi-TF alignment: zones aligned across timeframes are more reliable
    aligned_count = len(zone.aligned_tfs) if zone.aligned_tfs else 0
    if aligned_count >= 2:
        if "1d" in zone.aligned_tfs and "4h" in zone.aligned_tfs:
            bonus += 0.8
            bonus_tags.append("1d+4h对齐")
        else:
            bonus += 0.4
            bonus_tags.append(f"{aligned_count}TF对齐")

    # 2. Zone width quality: narrow zones are more precise
    if price > 0 and zone.width > 0:
        width_pct = zone.width / price * 100
        if width_pct < 0.5:
            bonus += 0.5
            bonus_tags.append("窄幅精准")
        elif width_pct < 1.5:
            bonus += 0.3
            bonus_tags.append("标准幅度")
        elif width_pct > 4.0:
            bonus -= 0.5
            bonus_tags.append("偏宽")

    # 3. Zone strength from interaction history
    if zone.strength >= 0.7:
        bonus += 0.3
        bonus_tags.append("高强度")

    total = round(min(8, max(0, base + bonus)), 1)

    # Build detail
    parts = [f"{zone.state} | 测试{n}破{b} | 强度{zone.strength:.0%} | {tfs}"]
    if bonus_tags:
        parts.append(" ".join(bonus_tags))
    detail = " | ".join(parts)
    if zone.flipped_from:
        detail = f"翻转自{zone.flipped_from} | " + detail

    return total, detail
def _score_position_distance(sr_result, price, direction):
    """C2: Distance to S/R zone v8.0 (0-5)"""
    if sr_result is None:
        return 2, "数据不足"
    zone = sr_result.get("nearest_support") if direction == "long" else sr_result.get("nearest_resistance")
    if zone is None:
        return 2, "未形成有效支阻区域"
    if zone.contains(price):
        return 5, f"入场价在支阻区内 [{zone.lower:,.4f}-{zone.upper:,.4f}]"
    dist_atr = abs(zone.distance_to(price)) / max(zone.atr_val, 0.0001)
    if dist_atr <= 0.5: s = 4
    elif dist_atr <= 1.0: s = 3
    elif dist_atr <= 2.0: s = 2
    else: s = 1
    return s, f"距区域{dist_atr:.1f}倍ATR | 区宽{zone.width/price*100:.1f}%"

def _score_position_rr_v81(rr_tp2):
    """C3: R:R quality v8.1 - hard gate at 1.5, scaled 0-7 (0-7)"""
    if rr_tp2 <= 0:
        return 0, "无法计算R:R"
    if rr_tp2 >= 10.0: s = 7
    elif rr_tp2 >= 5.0: s = 7
    elif rr_tp2 >= 3.5: s = 6
    elif rr_tp2 >= 3.0: s = 5
    elif rr_tp2 >= 2.5: s = 4
    elif rr_tp2 >= 2.0: s = 3
    elif rr_tp2 >= 1.8: s = 2
    elif rr_tp2 >= 1.5: s = 1
    else: s = 0
    extra = " [超高回报]" if rr_tp2 >= 10.0 else ""
    return s, f"R:R(TP2)={rr_tp2:.1f}:1{extra} 三段TP: 35%@1.5R + 50%@对手区 + 15%移动"

def _score_position_rr(entry, sl, tp, rr_mult=1.5, asset_type="crypto"):
    # Apply trading cost: crypto 0.1%x2, stock 0.05%, perp adds funding later
    cost_rate = 0.002 if asset_type == "crypto" else 0.001  # round-trip
    entry_cost = entry * cost_rate
    risk = abs(entry - sl)
    reward_raw = abs(tp - entry)
    reward = max(0, reward_raw - entry_cost)  # net reward after costs
    rr = reward / risk if risk > 0 else 0
    threshold = rr_mult
    if rr < threshold:
        return max(0, int(rr / threshold * 3)), f"R:R={rr:.1f}:1 (net of {cost_rate*100:.1f}% cost) < {threshold}:1 required"
    if rr >= threshold * 2: s = 7
    elif rr >= threshold * 1.5: s = 5
    elif rr >= threshold * 1.2: s = 4
    elif rr >= threshold: s = 3
    else: s = 2
    return s, f"R:R={rr:.1f}:1 net ({cost_rate*100:.1f}% cost, min={threshold}:1)"
    """C3: R:R ratio (0-7), uses rr_multiplier from trade type"""
    risk = abs(entry - sl)
    reward = abs(tp - entry)
    rr = reward / risk if risk > 0 else 0
    threshold = rr_mult  # minimum R:R from trade type table
    if rr < threshold:
        return max(0, int(rr / threshold * 3)), f"R:R={rr:.1f}:1 < {threshold}:1 required"
    if rr >= threshold * 2: s = 7
    elif rr >= threshold * 1.5: s = 5
    elif rr >= threshold * 1.2: s = 4
    elif rr >= threshold: s = 3
    else: s = 2
    return s, f"R:R={rr:.1f}:1 (min={threshold}:1)"


