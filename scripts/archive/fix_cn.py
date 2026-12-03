# -*- coding: utf-8 -*-
import os

files = {
    "backend/modules/opportunities/scoring/orchestrator.py": [
        ('"OK (simplified)"', '"正常(简化评估)"'),
        ('"1.2x ATR fallback"', '"1.2倍ATR回退"'),
        ('"Far target @ {best_tp2_label}" if best_tp2_label else "Far target"', '"远目标 @ {best_tp2_label}" if best_tp2_label else "远目标"'),
        ('"Structure 50% @ {best_tp2_label}" if best_tp2_label else "Structure 50%"', '"结构止盈50% @ {best_tp2_label}" if best_tp2_label else "结构止盈50%"'),
        ('f"P1 nearest structure ({tf_label})"', 'f"P1最近结构({tf_label})"'),
        ('"1.2x ATR fallback"', '"1.2倍ATR回退"'),
        ('f"{tf_label} swing ${v:,.4f}"', 'f"{tf_label}摆动点${v:,.4f}"'),
        ('f"{tf_label} prev high ${vf:,.4f}"', 'f"{tf_label}前高${vf:,.4f}"'),
        ('f"{tf_label} far high ${vf:,.4f}"', 'f"{tf_label}远前高${vf:,.4f}"'),
        ('f"{tf_label} prev low ${vf:,.4f}"', 'f"{tf_label}前低${vf:,.4f}"'),
        ('f"{tf_label} far low ${vf:,.4f}"', 'f"{tf_label}远前低${vf:,.4f}"'),
        ('f"S/R zone ${zone_tp:,.4f} [{tfs}]"', 'f"S/R区域${zone_tp:,.4f}[{tfs}]"'),
        ('f"Fixed 1.5R 35% @ ${tp1_price:,.4f}"', 'f"固定1.5R止盈35%@${tp1_price:,.4f}"'),
        ('"Below EMA21, wait to ${tl.entry_price:,.2f}"', '"低于EMA21, 等待至${tl.entry_price:,.2f}"'),
        ('"Above EMA21, wait to ${tl.entry_price:,.2f}"', '"高于EMA21, 等待至${tl.entry_price:,.2f}"'),
        ('"Far from EMA21, wait to ${tl.entry_price:,.2f}"', '"远离EMA21, 等待至${tl.entry_price:,.2f}"'),
        ('"1H RSI={rsi_1h} oversold, enter now"', '"1H RSI={rsi_1h}超卖, 即刻入场"'),
        ('"1H RSI={rsi_1h} overbought, enter now"', '"1H RSI={rsi_1h}超买, 即刻入场"'),
        ('"RSI={rsi_1h} elevated, wait for pullback to EMA21=${tl.entry_price:,.2f}"', '"RSI={rsi_1h}偏高, 等待回调至EMA21=${tl.entry_price:,.2f}"'),
        ('"RSI={rsi_1h} low, wait for rally to EMA21=${tl.entry_price:,.2f}"', '"RSI={rsi_1h}偏低, 等待反弹至EMA21=${tl.entry_price:,.2f}"'),
        ('"RSI={rsi_1h} OK, near EMA21 ({dist:.1f}%)"', '"RSI={rsi_1h}正常, 接近EMA21({dist:.1f}%)"'),
    ],
}

for fpath, replacements in files.items():
    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()
    for old, new in replacements:
        if old in content:
            content = content.replace(old, new)
    with open(fpath, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    print(f"Fixed {fpath}: {len(replacements)} replacements")

print("Done")
