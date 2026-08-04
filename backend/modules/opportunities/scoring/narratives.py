"""Trade logic, bear case and invalidation narrative generators."""
import re

def _clean_rationale(text):
    text = str(text)
    text = re.sub(r"np\.float64\(([\d.]+)\)", lambda m: f"{float(m.group(1)):.2f}", text)
    text = re.sub(r"(\d+\.\d{4})\d+", r"\1", text)
    return text

def _extract_number(text):
    nums = re.findall(r"[\d.]+", str(text))
    return nums[0] if nums else "?"

def _generate_trade_logic(c, ohlcv_data):
    """Generate flowing Chinese narrative for trade logic."""
    tt = c.trade_type
    tl = c.trade_levels
    details = {d.name: d for d in c.details}
    dir_cn = "\u505a\u591a" if c.direction == "long" else "\u505a\u7a7a"
    trend_cn = {"shun_da_shun_xiao": "\u987a\u5927\u987a\u5c0f", "shun_da_ni_xiao": "\u987a\u5927\u9006\u5c0f",
                "shun_xiao_ni_da": "\u987a\u5c0f\u9006\u5927", "ni_da_ni_xiao": "\u9006\u5927\u9006\u5c0f"}
    entry_cn = {"da_you_xiao_you": "\u5927\u53f3\u5c0f\u53f3", "da_you_xiao_zuo": "\u5927\u53f3\u5c0f\u5de6",
                "da_zuo_xiao_you": "\u5927\u5de6\u5c0f\u53f3", "da_zuo_xiao_zuo": "\u5927\u5de6\u5c0f\u5de6"}
    mode = trend_cn.get(tt.trend_mode, tt.trend_mode) + "\u00b7" + entry_cn.get(tt.entry_mode, tt.entry_mode)
    grade = tt.risk_grade if tt else "?"
    
    a1, a2, a3, a4 = details.get("A1_structure"), details.get("A2_ema"), details.get("A3_adx"), details.get("A4_mtf")
    b1, b2, b3, b4 = details.get("B1_rsi_slope"), details.get("B2_extreme"), details.get("B3_macd"), details.get("B4_volume")
    c1, c2, c3 = details.get("C1_sr"), details.get("C2_distance"), details.get("C3_rr")
    d1, d2 = details.get("D1_stop"), details.get("D2_vol")

    lines = []
    lines.append(f"{c.symbol}\u7684{dir_cn}\u4ea4\u6613\u5206\u6790\u3002\u5f53\u524d\u5f97\u5206{c.total:.0f}\u5206\uff0c\u7b49\u7ea7{grade}\uff0c\u5c5e\u4e8e{mode}\u7c7b\u578b\u3002")
    lines.append("")

    # Environment
    regime_1d_info = regime_1d.get("details", "") if 'regime_1d' in dir() else ""
    lines.append(f"\u73af\u5883\u5468\u671f\u65b9\u9762\uff0c{_narrate_structure(a1)}")
    if c.regime_1d == "ranging":
        lines.append(f"  1D\u5904\u4e8e\u9707\u8361\u533a\u95f4\uff0c\u4ef7\u683c\u5728\u652f\u6491\u548c\u963b\u529b\u4e4b\u95f4\u53cd\u590d\u6d4b\u8bd5\uff0c\u8d8b\u52bf\u7b56\u7565\u65e0\u6548\u3002")
    elif c.regime_1d == "trending":
        lines.append(f"  1D\u5904\u4e8e\u8d8b\u52bf\u533a\u95f4\uff0c\u987a\u52bf\u4ea4\u6613\u6709\u5229\u3002")
    if a2: lines.append(f"EMA\u6392\u5217\u65b9\u9762\uff0c{_narrate_ema(a2)}")
    if a3: lines.append(f"ADX\u8bfb\u6570\u4e3a{_extract_number(a3.rationale)}\uff0c{_narrate_adx(a3)}")
    if a4: lines.append(f"\u591a\u5468\u671f\u4e00\u81f4\u6027\u65b9\u9762\uff0c{_narrate_mtf(a4)}")
    lines.append("")

    # Trading signal
    lines.append(f"\u4ea4\u6613\u5468\u671f\u65b9\u9762\uff0c{_narrate_momentum(b1, b2, b3, b4, tl, dir_cn)}")
    lines.append("")

    # Position
    pos_text = _narrate_position(c1, c2, c3, tl)
    if pos_text: lines.append(pos_text)
    lines.append("")

    # Risk & execution
    risk_text = _narrate_risk(d1, d2, tt, c.risk_tags)
    if risk_text: lines.append(risk_text)
    lines.append("")

    return "\n".join(lines)


def _narrate_structure(a1):
    if not a1: return "\u5e02\u573a\u7ed3\u6784\u4fe1\u53f7\u4e0d\u660e\u663e\u3002"
    r = _clean_rationale(a1.rationale)
    if "bullish" in r.lower():
        return f"\u65e5\u7ebf\u548c4\u5c0f\u65f6\u5468\u671f\u5747\u5448\u73b0\u591a\u5934\u7ed3\u6784\uff0c\u9ad8\u4f4e\u70b9\u6301\u7eed\u62ac\u5347\uff0c\u4e0a\u5347\u8d8b\u52bf\u786e\u7acb\u3002"
    elif "bearish" in r.lower():
        return f"\u65e5\u7ebf\u548c4\u5c0f\u65f6\u5468\u671f\u5747\u5448\u73b0\u7a7a\u5934\u7ed3\u6784\uff0c\u4f4e\u9ad8\u70b9\u6301\u7eed\u4e0b\u964d\uff0c\u4e0b\u8dcc\u8d8b\u52bf\u786e\u7acb\u3002"
    return f"\u5e02\u573a\u7ed3\u6784\u4fe1\u53f7\u6df7\u5408\uff0c\u9700\u8c28\u614e\u5224\u65ad\u3002"


def _narrate_ema(a2):
    r = _clean_rationale(a2.rationale)
    if "bullish" in r.lower():
        return "\u591a\u6761EMA\u5747\u7ebf\u5448\u591a\u5934\u6392\u5217\uff0c\u77ed\u671f\u5747\u7ebf\u5728\u957f\u671f\u5747\u7ebf\u4e4b\u4e0a\uff0c\u8d8b\u52bf\u652f\u6491\u5145\u5206\u3002"
    elif "bearish" in r.lower():
        return "\u591a\u6761EMA\u5747\u7ebf\u5448\u7a7a\u5934\u6392\u5217\uff0c\u77ed\u671f\u5747\u7ebf\u5728\u957f\u671f\u5747\u7ebf\u4e4b\u4e0b\uff0c\u4e0b\u884c\u538b\u529b\u8f83\u5927\u3002"
    return "EMA\u5747\u7ebf\u6392\u5217\u4e0d\u591f\u660e\u786e\uff0c\u90e8\u5206\u5747\u7ebf\u7f20\u7ed5\uff0c\u65b9\u5411\u5f85\u786e\u8ba4\u3002"


def _narrate_adx(a3):
    try:
        n = float(_extract_number(a3.rationale))
    except (ValueError, IndexError):
        return "趋势判断数据异常。"
    if n >= 40: return "\u8d8b\u52bf\u975e\u5e38\u5f3a\u52b2\uff0c\u987a\u52bf\u4ea4\u6613\u6709\u5229\u3002"
    if n >= 25: return "\u5904\u4e8e\u6709\u6548\u8d8b\u52bf\u533a\u95f4\uff0c\u65b9\u5411\u6027\u4ea4\u6613\u53ef\u884c\u3002"
    if n >= 20: return "\u8d8b\u52bf\u5f31\uff0c\u9700\u5173\u6ce8\u662f\u5426\u8f6c\u4e3a\u9707\u8361\u5e02\u573a\u3002"
    return "\u8d8b\u52bf\u4e0d\u660e\u663e\uff0c\u53ef\u80fd\u5904\u4e8e\u9707\u8361\u5e02\u573a\uff0c\u5efa\u8bae\u89c2\u671b\u3002"


def _narrate_mtf(a4):
    r = _clean_rationale(a4.rationale)
    if "+" in r:
        count = r.count("+")
        if count >= 2: return "\u591a\u4e2a\u5468\u671f\u65b9\u5411\u4e00\u81f4\uff0c\u4fe1\u53f7\u53ef\u9760\u6027\u9ad8\u3002"
        return "\u90e8\u5206\u5468\u671f\u65b9\u5411\u4e00\u81f4\uff0c\u4fe1\u53f7\u53ef\u9760\u6027\u4e2d\u7b49\u3002"
    return "\u591a\u4e2a\u5468\u671f\u65b9\u5411\u4e0d\u4e00\u81f4\uff0c\u5b58\u5728\u51b2\u7a81\uff0c\u8fd9\u662f\u4e00\u4e2a\u9700\u8981\u6ce8\u610f\u7684\u98ce\u9669\u70b9\u3002"


def _narrate_momentum(b1, b2, b3, b4, tl, dir_cn):
    parts = []
    if b2:
        r = _clean_rationale(b2.rationale)
        parts.append(f"RSI\u5904\u4e8e{r}\u3002")
    if b1:
        r = _clean_rationale(b1.rationale)
        if "strong" in r.lower() or "+" in r:
            parts.append(f"RSI\u52a8\u91cf\u5411\u4e0a\uff0c\u8d8b\u52bf\u52a0\u901f\u4e2d\u3002")
        elif "reverse" in r.lower():
            parts.append(f"RSI\u52a8\u91cf\u51fa\u73b0\u8870\u7aed\u8ff9\u8c61\uff0c\u9700\u8c28\u614e\u3002")
        else:
            parts.append(f"RSI\u52a8\u91cf\u5e73\u7a33\u3002")
    if b3:
        r = _clean_rationale(b3.rationale)
        if "up" in r.lower():
            parts.append("MACD\u91d1\u53c9\u4fe1\u53f7\u5f62\u6210\uff0c\u52a8\u91cf\u786e\u8ba4\u3002")
        elif "down" in r.lower():
            parts.append("MACD\u6b7b\u53c9\u4fe1\u53f7\u5f62\u6210\uff0c\u4e0b\u884c\u52a8\u91cf\u589e\u5f3a\u3002")
        else:
            parts.append("MACD\u4fe1\u53f7\u4e2d\u6027\uff0c\u6682\u65e0\u660e\u786e\u4ea4\u53c9\u3002")
    if b4:
        r = _clean_rationale(b4.rationale)
        if "aligned=True" in r or "aligned: True" in r:
            parts.append("\u6210\u4ea4\u91cf\u4e0e\u65b9\u5411\u4e00\u81f4\uff0c\u7a81\u7834\u6709\u6548\u3002")
        else:
            parts.append("\u6210\u4ea4\u91cf\u504f\u4f4e\uff0c\u7a81\u7834\u7f3a\u4e4f\u653e\u91cf\u914d\u5408\u3002")
    if tl and tl.entry_rationale:
        parts.append(f"\u5165\u573a\u4fe1\u53f7\uff1a{tl.entry_rationale}\u3002")
    return "".join(parts) if parts else "\u4ea4\u6613\u4fe1\u53f7\u4e2d\u6027\uff0c\u7b49\u5f85\u66f4\u597d\u65f6\u673a\u3002"


def _narrate_position(c1, c2, c3, tl):
    if not tl: return ""
    risk = abs(tl.entry_price - tl.stop_loss)
    reward = abs(tl.take_profit - tl.entry_price)
    rr = reward / risk if risk > 0 else 0
    lines = []
    lines.append(f"\u4ef7\u683c\u4f4d\u7f6e\u65b9\u9762\uff0c\u5f53\u524d\u5165\u573a\u4ef7\u4e3a${tl.entry_price:,.4f}\uff0c\u6b62\u635f\u4f4d\u4e8e${tl.stop_loss:,.4f}\uff0c\u76ee\u6807\u4ef7\u4e3a${tl.take_profit:,.4f}\uff0c\u76c8\u4e8f\u6bd4\u4e3a{rr:.1f}:1\u3002")
    if c1:
        r = _clean_rationale(c1.rationale)
        if "detected" in r.lower() and "no" not in r.lower():
            lines.append(f"\u652f\u6491\u963b\u529b\u4f4d\u7f6e\u6e05\u6670\uff0c{r}\u3002")
        else:
            lines.append("\u652f\u6491\u963b\u529b\u4f4d\u7f6e\u4e0d\u591f\u660e\u786e\uff0c\u76ee\u6807\u4ef7\u4ee5ATR\u500d\u6570\u8ba1\u7b97\u3002")
    if c2:
        r = _clean_rationale(c2.rationale)
        lines.append(f"\u5165\u573a\u4f4d\u7f6e\u4e0e\u5173\u952e\u4f4d\u7684\u8ddd\u79bb\uff1a{r}\u3002")
    return "".join(lines)


def _narrate_risk(d1, d2, tt, risk_tags):
    lines = []
    lines.append(f"\u98ce\u9669\u63a7\u5236\u65b9\u9762\uff0c")
    if d1:
        r = _clean_rationale(d1.rationale)
        if "swing" in r.lower() or "pattern" in r.lower() or "Double" in r:
            lines.append(f"\u6b62\u635f\u4f4d\u7f6e\u6709\u6548\uff0c\u57fa\u4e8e{r}\u3002")
        else:
            lines.append(f"\u6b62\u635f\u91c7\u7528ATR\u500d\u6570\u6cd5\uff0c\u4fdd\u62a4\u6027\u4e00\u822c\u3002")
    if d2:
        r = _clean_rationale(d2.rationale)
        lines.append(f"\u6ce2\u52a8\u7387\u72b6\u6001\uff1a{r}\u3002")
    pos = tt.position_pct if tt else 0
    lines.append(f"\u5efa\u8bae\u4ed3\u4f4d{pos}%\uff0cR:R\u8981\u6c42\u2265{tt.rr_multiplier if tt else 1.5}:1\u3002")
    if risk_tags:
        tag_map = {"RANGING": "\u9707\u8361\u5e02\u573a", "NO_DIRECTION": "\u65b9\u5411\u4e0d\u660e", "EXTREME_VOL": "\u6ce2\u52a8\u8fc7\u5927",
                   "POOR_RR": "\u76c8\u4e8f\u6bd4\u4e0d\u4f73", "MTF_CONFLICT": "\u591a\u5468\u671f\u51b2\u7a81", "EXCLUDED": "\u5df2\u6392\u9664"}
        tags = [tag_map.get(t, t) for t in risk_tags if t != "EXCLUDED"]
        if tags:
            lines.append(f"\u9700\u6ce8\u610f\u7684\u98ce\u9669\u70b9\uff1a{', '.join(tags)}\u3002")
    return "".join(lines)


def _generate_bear_case(c):
    """Generate bear case in flowing Chinese narrative."""
    details = sorted(c.details, key=lambda d: d.score_0_100 / max(d.max_score, 1))
    weak = [d for d in details if (d.score_0_100 / max(d.max_score, 1)) < 0.5][:3]
    if not weak:
        return "\u5404\u9879\u6307\u6807\u8868\u73b0\u826f\u597d\uff0c\u6682\u672a\u53d1\u73b0\u660e\u663e\u7684\u53cd\u5411\u98ce\u9669\u70b9\u3002"
    
    risk_texts = {
        "A1_structure": "\u82e5\u4ef7\u683c\u8dcc\u7834\u5173\u952e\u6446\u52a8\u4f4e\u70b9\uff0c\u591a\u5934\u7ed3\u6784\u5c06\u88ab\u7834\u574f\uff0c\u8d8b\u52bf\u903b\u8f91\u5931\u6548",
        "A2_ema": "EMA\u5747\u7ebf\u6392\u5217\u53ef\u80fd\u53d1\u751f\u53cd\u8f6c\uff0c\u5173\u6ce8\u6b7b\u53c9\u4fe1\u53f7",
        "A3_adx": "\u8d8b\u52bf\u5f3a\u5ea6\u4e0d\u8db3\uff0c\u53ef\u80fd\u9677\u5165\u9707\u8361\u5e02\u573a\uff0c\u65b9\u5411\u6027\u4ea4\u6613\u53d7\u632b",
        "A4_mtf": "\u591a\u5468\u671f\u65b9\u5411\u4e0d\u4e00\u81f4\uff0c\u77ed\u671f\u4e0e\u4e2d\u671f\u4fe1\u53f7\u51b2\u7a81\uff0c\u53ef\u80fd\u5bfc\u81f4\u5047\u7a81\u7834",
        "B2_extreme": "RSI\u672a\u8fbe\u5230\u6781\u7aef\u533a\u57df\uff0c\u66f4\u597d\u7684\u5165\u573a\u70b9\u53ef\u80fd\u5728\u66f4\u6df1\u7684\u56de\u8c03\u4e2d\u51fa\u73b0",
        "B4_volume": "\u6210\u4ea4\u91cf\u4e0d\u8db3\uff0c\u7a81\u7834\u7f3a\u4e4f\u53c2\u4e0e\u5ea6\uff0c\u5047\u7a81\u7834\u98ce\u9669\u8f83\u9ad8",
        "C1_sr": "\u652f\u6491\u963b\u529b\u4f4d\u7f6e\u4e0d\u591f\u53ef\u9760\uff0c\u89e6\u53ca\u6b21\u6570\u5c11\uff0c\u53ef\u80fd\u65e0\u6cd5\u627f\u63a5\u4ef7\u683c",
        "D2_vol": "\u6ce2\u52a8\u7387\u504f\u9ad8\u6216\u504f\u4f4e\uff0c\u6b62\u635f\u8bbe\u7f6e\u53ef\u80fd\u4e0d\u591f\u5408\u7406",
    }
    
    lines = [f"\u5bf9\u4e8e{c.symbol}\u7684\u4ea4\u6613\u8ba1\u5212\uff0c\u4ee5\u4e0b\u60c5\u51b5\u53ef\u80fd\u5bfc\u81f4\u4ea4\u6613\u5931\u8d25\uff1a"]
    for i, d in enumerate(weak, 1):
        reason = risk_texts.get(d.name, f"{d.label}\u8868\u73b0\u8f83\u5f31\uff08\u5f97\u5206{d.score_0_100:.0f}/{d.max_score}\uff09")
        lines.append(f"{i}\u3001{reason}\u3002")
    return "\n".join(lines)


def _generate_invalidation(c, atr_pct):
    """Generate invalidation conditions in natural Chinese."""
    tl = c.trade_levels
    if not tl: return "\u6570\u636e\u4e0d\u8db3\uff0c\u65e0\u6cd5\u751f\u6210\u5931\u6548\u6761\u4ef6\u3002"
    
    fee = 0.001
    lines = []
    lines.append(f"\u786c\u6b62\u635f\u4ef7\u4f4d\u4e3a${tl.stop_loss:,.4f}\uff0c\u4ef7\u683c\u8dcc\u7834\u6b64\u4f4d\u7acb\u5373\u79bb\u573a\u3002")
    lines.append("")
    lines.append(f"\u903b\u8f91\u6b62\u635f\u65b9\u9762\uff0c\u8003\u8651\u5230{fee*100:.1f}%\u7684\u4ea4\u6613\u8d39\u7528\uff0c\u903b\u8f91\u6b62\u635f\u9700\u8981\u81f3\u5c11{fee*200:.1f}%\u7684\u53cd\u5411\u6ce2\u52a8\u624d\u89e6\u53d1\uff0c\u907f\u514d\u9891\u7e41\u5c0f\u4e8f\u3002")
    
    d = c.direction
    if d == "long":
        lines.append(f"\u82e51\u5c0f\u65f6\u6536\u76d8\u4ef7\u4f4e\u4e8eEMA55\uff08\u7ea6${tl.entry_price*0.98:,.2f}\uff09\uff0c\u5e94\u51cf\u4ed3\u4e00\u534a\u3002")
        lines.append(f"\u82e54\u5c0f\u65f6\u5468\u671f\u51fa\u73b0\u66f4\u4f4e\u7684\u9ad8\u70b9\uff08LH\uff09\uff0c\u8bf4\u660e\u591a\u5934\u52a8\u80fd\u8870\u7aed\uff0c\u5e94\u5168\u90e8\u79bb\u573a\u3002")
    else:
        lines.append(f"\u82e51\u5c0f\u65f6\u6536\u76d8\u4ef7\u9ad8\u4e8eEMA55\uff08\u7ea6${tl.entry_price*1.02:,.2f}\uff09\uff0c\u5e94\u51cf\u4ed3\u4e00\u534a\u3002")
        lines.append(f"\u82e54\u5c0f\u65f6\u5468\u671f\u51fa\u73b0\u66f4\u9ad8\u7684\u4f4e\u70b9\uff08HL\uff09\uff0c\u8bf4\u660e\u7a7a\u5934\u52a8\u80fd\u8870\u7aed\uff0c\u5e94\u5168\u90e8\u79bb\u573a\u3002")
    
    lines.append("")
    lines.append(f"\u65f6\u95f4\u6b62\u635f\u65b9\u9762\uff0c\u6301\u4ed3\u8d852\u5c0f\u65f6\u672a\u89e6\u53caTP1\uff0c\u5e94\u5c06\u6b62\u635f\u79fb\u81f3\u6210\u672c\u4ef7\u3002\u6301\u4ed3\u8d85\u8fc74\u5c0f\u65f6\u6ca1\u6709\u8d85\u8fc7{fee*100:.1f}%\u7684\u76c8\u5229\uff0c\u5e94\u51cf\u4ed3\u4e00\u534a\u3002\u6301\u4ed3\u8d85\u8fc724\u5c0f\u65f6\u672a\u89e6\u53caTP1\uff0c\u5efa\u8bae\u5168\u90e8\u79bb\u573a\u3002")
    
    if atr_pct > 5:
        lines.append("")
        lines.append(f"\u5f53\u524d\u6ce2\u52a8\u7387\u4e3a{atr_pct:.1f}%\uff0c\u5c5e\u4e8e\u9ad8\u6ce2\u52a8\u73af\u5883\uff0c\u5efa\u8bae\u653e\u5bbd\u786c\u6b62\u635f0.5\u500dATR\uff0c\u5e76\u964d\u4f4e\u4ed3\u4f4d30%\u3002")
    
    return "\n".join(lines)


