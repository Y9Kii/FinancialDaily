"""前向撮合：给定交易计划与之后的 K 线，模拟成交并计算 R 倍数。

保守假设
--------
- 同一根 K 线内同时触及止损与止盈时，**按止损先成交**
- 开盘价已越过止损时，**按开盘价成交**（跳空穿损，亏损大于 1R）
- TP1 触发后，止损上移到成本价
- A 股涨跌停由调用方先过滤（本模块只处理价格路径）

R 倍数定义：`(成交价 - 入场价) / 初始风险`，再扣除往返成本。
"""
from __future__ import annotations

import pandas as pd


def simulate(entry: float, stop: float, tp1: float, tp2: float,
             direction: str, bars: pd.DataFrame,
             cost_rate: float = 0.002) -> dict | None:
    """返回 {r_multiple, hit_tp1, bars_held, gap_beyond_stop, exit_reason}。"""
    risk = abs(entry - stop)
    if risk <= 0 or bars is None or bars.empty:
        return None

    target = tp2 if tp2 and tp2 > 0 else tp1
    if target <= 0:
        return None

    cost_r = cost_rate * entry / risk
    stop_level = stop
    hit_tp1 = False

    for i, (ts, row) in enumerate(bars.iterrows()):
        o, h, l = float(row["open"]), float(row["high"]), float(row["low"])

        if direction == "long":
            if o <= stop_level:  # 跳空穿损
                return _out((o - entry) / risk, cost_r, hit_tp1, i, True, "gap_stop", o, ts)
            if l <= stop_level:  # 盘中触发止损
                return _out((stop_level - entry) / risk, cost_r, hit_tp1, i, False, "stop", stop_level, ts)
            if not hit_tp1 and h >= tp1:
                hit_tp1 = True
                stop_level = max(stop_level, entry)  # 保本
            if h >= target:
                return _out((target - entry) / risk, cost_r, hit_tp1, i, False, "target", target, ts)
        else:
            if o >= stop_level:
                return _out((entry - o) / risk, cost_r, hit_tp1, i, True, "gap_stop", o, ts)
            if h >= stop_level:
                return _out((entry - stop_level) / risk, cost_r, hit_tp1, i, False, "stop", stop_level, ts)
            if not hit_tp1 and l <= tp1:
                hit_tp1 = True
                stop_level = min(stop_level, entry)
            if l <= target:
                return _out((entry - target) / risk, cost_r, hit_tp1, i, False, "target", target, ts)

    last = float(bars["close"].iloc[-1])
    r = (last - entry) / risk if direction == "long" else (entry - last) / risk
    return _out(r, cost_r, hit_tp1, len(bars) - 1, False, "timeout", last, bars.index[-1])


def _out(r: float, cost_r: float, hit_tp1: bool, held: int, gap: bool,
         reason: str, price: float, ts) -> dict:
    return {
        "r_gross": round(r, 4),
        "r_multiple": round(r - cost_r, 4),
        "hit_tp1": bool(hit_tp1),
        "bars_held": int(held),
        "gap_beyond_stop": bool(gap),
        "exit_reason": reason,
        "exit_price": round(price, 4),
        "exit_time": str(ts),
    }
