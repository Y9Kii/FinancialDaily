"""实验 6 Stage A：测量「打止损前，一笔交易最大能走多远」。

处理
----
- 入场必须真实成交（挂单价被触及），否则跳过
- 观察窗口 60 天（不受原 14 天标签限制）
- 止损打掉后停止统计
- 分组：市场 / 池 / ATR 三分位 / ADX 三分位
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
DATA = ROOT / "data" / "backtest"
KS = [2, 3, 4, 6, 8]
MAX_DAYS = 60
FILL_DAYS = 14


class SymbolBars:
    def __init__(self, market: str, symbol: str):
        p = DATA / market / symbol / "1h.parquet"
        self.ok = False
        if not p.exists():
            return
        df = pd.read_parquet(p)
        if df.empty:
            return
        self.idx = df.index
        self.high = df["high"].to_numpy(float)
        self.low = df["low"].to_numpy(float)
        self.ok = True


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=["entry", "stop", "date"])
    print(f"样本 {len(df)}")

    cache: dict[tuple[str, str], SymbolBars] = {}
    rows = []
    skipped_fill = 0
    skipped_short = 0

    for i, r in enumerate(df.itertuples(index=False)):
        key = (r.market, r.symbol)
        if key not in cache:
            cache[key] = SymbolBars(r.market, r.symbol)
        sb = cache[key]
        if not sb.ok:
            skipped_short += 1
            continue

        t0 = pd.Timestamp(r.date)
        i0 = int(np.searchsorted(sb.idx.values, t0.to_datetime64(), side="right"))
        if i0 >= len(sb.idx):
            continue
        i_fill_end = int(np.searchsorted(sb.idx.values,
                                         (t0 + pd.Timedelta(days=FILL_DAYS)).to_datetime64(),
                                         side="right"))
        entry, stop = float(r.entry), float(r.stop)
        risk = abs(entry - stop)
        if risk <= 0 or risk / entry < 0.002 or risk / entry > 0.2:
            continue
        long = r.direction == "long"

        seg_hi = sb.high[i0:i_fill_end]
        seg_lo = sb.low[i0:i_fill_end]
        if long:
            fill_rel = np.where(seg_lo <= entry)[0]
        else:
            fill_rel = np.where(seg_hi >= entry)[0]
        if len(fill_rel) == 0:
            skipped_fill += 1
            continue
        j = i0 + int(fill_rel[0])

        i_end = int(np.searchsorted(sb.idx.values,
                                    (t0 + pd.Timedelta(days=MAX_DAYS)).to_datetime64(),
                                    side="right"))
        hi = sb.high[j:i_end]
        lo = sb.low[j:i_end]
        if len(hi) < 3:
            continue

        # 逐根推进：先判止损，再更新 MFE
        stop_hit = False
        mfe = 0.0
        bars_to_mfe = 0
        hit = {k: False for k in KS}
        for n in range(len(hi)):
            if long:
                if lo[n] <= stop:
                    stop_hit = True
                    break
                adv = (hi[n] - entry) / risk
            else:
                if hi[n] >= stop:
                    stop_hit = True
                    break
                adv = (entry - lo[n]) / risk
            if adv > mfe:
                mfe = adv
                bars_to_mfe = n
            for k in KS:
                if not hit[k] and adv >= k:
                    hit[k] = True

        rows.append({
            "market": r.market, "pool": r.pool, "atr_pct": getattr(r, "atr_pct", 0),
            "adx": getattr(r, "A3_adx", 0), "rr_plan": r.rr_tp2,
            "mfe": mfe, "bars_to_mfe": bars_to_mfe, "stop_hit": stop_hit,
            **{f"hit{k}": hit[k] for k in KS},
        })
        if i % 5000 == 0:
            print(f"  {i}/{len(df)}  已收集 {len(rows)}", flush=True)

    d = pd.DataFrame(rows)
    print(f"\n有效 {len(d)} 笔（跳过未成交 {skipped_fill}、数据缺失 {skipped_short}）")
    if d.empty:
        return 0

    def report(title: str, g: pd.DataFrame) -> None:
        if len(g) < 300:
            return
        q = g["mfe"].quantile([0.5, 0.7, 0.8, 0.9]).round(2).to_dict()
        hit = {k: g[f"hit{k}"].mean() * 100 for k in KS}
        print(f"{title:<22} n={len(g):<6} MFE中位={q[0.5]:.2f} "
              f"70%={q[0.7]:.2f} 80%={q[0.8]:.2f} 90%={q[0.9]:.2f}  "
              + " ".join(f"{k}R={v:.1f}%" for k, v in hit.items()))

    print(f"\n{'分组':<22}{'样本':>7}  {'MFE 分布':<40}{'到达概率'}")
    report("全部", d)
    print()
    for m in ["cn", "crypto", "us"]:
        report(f"市场 {m}", d[d["market"] == m])

    print("\n--- 按 ATR% 三分位（各市场内）---")
    for m in ["cn", "crypto", "us"]:
        sub = d[d["market"] == m].copy()
        if len(sub) < 300:
            continue
        try:
            sub["atr_b"] = pd.qcut(sub["atr_pct"], 3, labels=["低波动", "中波动", "高波动"], duplicates="drop")
        except ValueError:
            continue
        for b, g in sub.groupby("atr_b", observed=True):
            report(f"{m} {b}", g)

    print("\n--- 按 ADX 三分位 ---")
    for m in ["cn", "crypto", "us"]:
        sub = d[d["market"] == m].copy()
        if len(sub) < 300 or sub["adx"].nunique() < 3:
            continue
        codes = pd.qcut(sub["adx"], 3, labels=False, duplicates="drop")
        if codes.nunique() < 2:
            continue
        names = {0: "弱趋势", 1: "中趋势", 2: "强趋势"}
        sub["adx_b"] = codes.map(names)
        for b, g in sub.groupby("adx_b", observed=True):
            report(f"{m} {b}", g)

    d.to_parquet(ROOT / "reports" / "_probe" / "mfe_study.parquet", index=False)
    print("\n明细已存 reports/_probe/mfe_study.parquet")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
