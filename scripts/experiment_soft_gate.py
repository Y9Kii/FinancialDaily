"""实验 1d：硬门槛 vs 软扣分 vs 不筛，三种策略的三折对比。

- 硬门槛：不达标直接剔除
- 软扣分：不达标扣 N 分后仍参与排序
- 不筛：原样
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
OUT = ROOT / "reports" / "_probe" / "soft_gate.json"

GATE = {"A1": 10, "ADX": 6}
PENALTIES = [10, 20, 30]


def top10(df: pd.DataFrame, col: str = "score"):
    n = len(df)
    if n == 0:
        return 0, 0.0, 0.0
    k = max(1, int(n * 0.10))
    top = df.nlargest(k, col)
    r = top["r_multiple"].clip(-1.5, 5)
    return n, float(r.mean()), float((top["r_multiple"] > 0).mean() * 100)


def main() -> int:
    df = pd.read_parquet(SRC)
    df["date"] = pd.to_datetime(df["date"])
    fail = (df["A1_structure"] < GATE["A1"]) | (df["A3_adx"] < GATE["ADX"])
    print(f"样本={len(df)}  不达标占比={fail.mean()*100:.1f}%\n")

    for p in PENALTIES:
        df[f"score_soft{p}"] = df["score"] - p * fail.astype(int)
    hard = df[~fail]

    s = df.sort_values("date")
    dates = sorted(s["date"].unique())
    seg = len(dates) // 4

    rows = []
    for k in range(1, 4):
        end = dates[seg * k - 1]
        nxt = dates[min(seg * (k + 1) - 1, len(dates) - 1)]
        test = s[(s["date"] > end) & (s["date"] <= nxt)]
        row = {"fold": k, "range": f"{str(end)[:10]}~{str(nxt)[:10]}", "n": len(test)}
        n, r, w = top10(test, "score")
        row["baseline"] = round(r, 3)
        n, r, w = top10(hard[hard["date"].isin(test["date"])], "score")
        row["hard"] = round(r, 3)
        for p in PENALTIES:
            n, r, w = top10(test, f"score_soft{p}")
            row[f"soft{p}"] = round(r, 3)
        rows.append(row)

    out = pd.DataFrame(rows)
    print("=== 三折对比（Top10 均 R）===")
    print(out.to_string(index=False))

    print("\n=== 全区间（所有样本合在一起）===")
    n, r, w = top10(df, "score")
    print(f"baseline   n={n} R={r:.3f} 胜率={w:.1f}%")
    n, r, w = top10(hard, "score")
    print(f"hard       n={n} R={r:.3f} 胜率={w:.1f}%")
    for p in PENALTIES:
        n, r, w = top10(df, f"score_soft{p}")
        print(f"soft(-{p})  n={n} R={r:.3f} 胜率={w:.1f}%")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"folds": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n结果: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
