"""实验 5：止盈目标多远最优。

对同一批样本，用不同固定倍数目标重放，比较期望 R。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.forward import simulate  # noqa: E402

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
DATA = ROOT / "data" / "backtest"
COST = {"crypto": 0.002, "us": 0.001, "cn": 0.001}
MULTIPLES = [2, 3, 4, 6]
HORIZON_DAYS = 60

_cache: dict[tuple[str, str], pd.DataFrame | None] = {}


def bars_for(market: str, symbol: str) -> pd.DataFrame | None:
    key = (market, symbol)
    if key in _cache:
        return _cache[key]
    df = None
    p = DATA / market / symbol / "1d.parquet"
    if p.exists():
        try:
            df = pd.read_parquet(p)
        except Exception:
            df = None
    _cache[key] = df
    return df


def main() -> int:
    df = pd.read_parquet(SRC)
    df = df.dropna(subset=["entry", "stop", "tp1", "rr_tp2"])
    df = df[df["rr_tp2"] > 0]
    print(f"样本 {len(df)}")

    results: dict[str, list[dict]] = {f"{k}R": [] for k in MULTIPLES}
    results["计划目标"] = []
    mismatch = []

    for i, r in enumerate(df.itertuples(index=False)):
        bars = bars_for(r.market, r.symbol)
        if bars is None or bars.empty:
            continue
        start = pd.Timestamp(r.date) + pd.Timedelta(days=1)
        end = pd.Timestamp(r.date) + pd.Timedelta(days=HORIZON_DAYS)
        seg = bars[(bars.index > start) & (bars.index <= end)]
        if len(seg) < 3:
            continue

        entry, stop = float(r.entry), float(r.stop)
        risk = abs(entry - stop)
        if risk <= 0:
            continue
        risk_pct = risk / entry
        if risk_pct < 0.002 or risk_pct > 0.2:
            continue

        direction = "long" if r.direction == "long" else "short"
        cost = COST.get(r.market, 0.002)
        sign = 1 if direction == "long" else -1

        def run(target_mult: float | None = None, target_price: float | None = None):
            # 保留原计划的 TP1（触发后止损移到成本价），只改最终目标
            tp1 = float(r.tp1) if r.tp1 and float(r.tp1) > 0 else entry + sign * 1.5 * risk
            tp = target_price if target_price is not None else entry + sign * target_mult * risk
            if tp <= 0:
                return None
            return simulate(entry, stop, tp1, tp, direction, seg, cost_rate=cost)

        base = run(target_price=float(r.tp2) if r.tp2 and r.tp2 > 0 else entry + sign * float(r.rr_tp2) * risk)
        if base:
            results["计划目标"].append({"market": r.market, **base})
            mismatch.append(abs(base["r_multiple"] - float(r.r_multiple)))

        for k in MULTIPLES:
            out = run(target_mult=k)
            if out:
                results[f"{k}R"].append({"market": r.market, **out})

        if i % 5000 == 0:
            print(f"  {i}/{len(df)}", flush=True)

    print(f"\n重放与样本记录的平均偏差（计划目标）: {np.mean(mismatch):.3f}")

    print(f"\n{'变体':<10}{'样本':>8}{'均R':>9}{'中位R':>9}{'命中率':>9}{'胜率':>8}")
    for name, rows in results.items():
        if not rows:
            continue
        d = pd.DataFrame(rows)
        d["r"] = d["r_multiple"].clip(-1.5, 5)
        hit = (d["exit_reason"] == "target").mean() * 100
        win = (d["r_multiple"] > 0).mean() * 100
        print(f"{name:<10}{len(d):>8}{d['r'].mean():>9.3f}{d['r'].median():>9.3f}"
              f"{hit:>8.1f}%{win:>7.1f}%")

    print("\n=== 分市场（缩尾均 R）===")
    for name, rows in results.items():
        if not rows:
            continue
        d = pd.DataFrame(rows)
        d["r"] = d["r_multiple"].clip(-1.5, 5)
        g = d.groupby("market")["r"].mean().round(3)
        print(f"{name:<10} " + "  ".join(f"{m}={v:+.3f}" for m, v in g.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
