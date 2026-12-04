"""实验 1：门控（gating）是否比纯加权排序更有效。

思路
----
现版评分是「18 指标加权求和」，允许弱结构被高动量补偿。
门控版先剔除不满足必要条件的样本，再看剩下的排序质量。

评价指标
--------
- 秩相关 rho(score, R)：排序能力
- Top 10% 平均 R：实际可交易部分的表现
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports" / "_probe" / "samples_detail.parquet"
OUT = ROOT / "reports" / "_probe" / "gating_experiment.json"

# 门控条件（用指标得分做阈值；A1/A3/A2 见 scoring 定义）
GATES = {
    "baseline（现版）": lambda d: pd.Series(True, index=d.index),
    "G1 结构强": lambda d: d["A1_structure"] >= 8,
    "G2 结构强+ADX有效": lambda d: (d["A1_structure"] >= 8) & (d["A3_adx"] >= 4),
    "G3 +EMA排列": lambda d: (d["A1_structure"] >= 8) & (d["A3_adx"] >= 4) & (d["A2_ema"] >= 6),
    "G4 +盈亏比2~6": lambda d: (d["A1_structure"] >= 8) & (d["A3_adx"] >= 4) & d["rr_tp2"].between(2, 6),
}


def evaluate(df: pd.DataFrame, name: str) -> dict:
    n = len(df)
    if n < 50:
        return {"name": name, "n": n, "skipped": True}
    rho = df[["score", "r_multiple"]].rank().corr().iloc[0, 1]
    k = max(1, int(n * 0.10))
    top = df.nlargest(k, "score")
    r = top["r_multiple"].clip(-1.5, 5)
    return {
        "name": name,
        "n": int(n),
        "rho": round(float(rho), 3),
        "top10_n": int(k),
        "top10_mean_r": round(float(r.mean()), 3),
        "top10_win_rate": round(float((top["r_multiple"] > 0).mean() * 100), 1),
        "overall_mean_r": round(float(df["r_multiple"].clip(-1.5, 5).mean()), 3),
    }


def main() -> int:
    df = pd.read_parquet(SRC)
    print(f"样本={len(df)} 市场={sorted(df['market'].unique())}\n")

    results = []
    for name, cond in GATES.items():
        mask = cond(df).fillna(False)
        sub = df[mask]
        results.append(evaluate(sub, name))

    print(f"{'策略':<22}{'样本':>8}{'rho':>8}{'Top10均R':>10}{'胜率':>8}")
    for r in results:
        if r.get("skipped"):
            print(f"{r['name']:<22}{r['n']:>8}   (样本不足)")
            continue
        print(f"{r['name']:<22}{r['n']:>8}{r['rho']:>8.3f}{r['top10_mean_r']:>10.3f}{r['top10_win_rate']:>7.1f}%")

    print("\n=== 分市场（门控 vs 基线 rho）===")
    for market in sorted(df["market"].unique()):
        sub = df[df["market"] == market]
        row = {"market": market}
        for name, cond in GATES.items():
            mask = cond(sub).fillna(False)
            s = sub[mask]
            if len(s) >= 50:
                row[name] = round(float(s[["score", "r_multiple"]].rank().corr().iloc[0, 1]), 3)
            else:
                row[name] = None
        print(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"overall": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n结果: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
