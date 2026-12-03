"""按分位数校准等级阈值。

目标（累计口径）：
    SSS = 前 1%、SS = 前 5%、S = 前 20%、A = 前 50%、B = 前 85%、C = 其余

分市场 + 分池各自计算，互不混合。

用法：
    python scripts/calibrate_grades.py --samples reports/_probe/samples_all.parquet
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TARGET = {"SSS": 0.99, "SS": 0.95, "S": 0.80, "A": 0.50, "B": 0.15}
MIN_SAMPLES = 200


def calibrate(df: pd.DataFrame) -> dict:
    out: dict = {}
    for (market, pool), g in df.groupby(["market", "pool"]):
        scores = g["score"].dropna()
        n = len(scores)
        entry = {"n": int(n)}
        if n < MIN_SAMPLES:
            entry["warning"] = f"样本不足 {MIN_SAMPLES}，阈值仅供参考"
        for grade, q in TARGET.items():
            entry[grade] = round(float(scores.quantile(q)), 1)
        out.setdefault(market, {})[pool] = entry
    return out


def verify(df: pd.DataFrame, thresholds: dict) -> pd.DataFrame:
    """用新阈值回算各等级占比，验证是否落在目标区间。"""
    rows = []
    for (market, pool), g in df.groupby(["market", "pool"]):
        t = thresholds.get(market, {}).get(pool)
        if not t:
            continue
        s = g["score"]
        grade = pd.cut(
            s,
            bins=[-float("inf"), t["B"], t["A"], t["S"], t["SS"], t["SSS"], float("inf")],
            labels=["C", "B", "A", "S", "SS", "SSS"],
        )
        dist = grade.value_counts(normalize=True).sort_index()
        row = {"market": market, "pool": pool, "n": len(s)}
        for k in ("SSS", "SS", "S", "A", "B", "C"):
            row[k] = round(float(dist.get(k, 0)) * 100, 2)
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", default=str(ROOT / "reports" / "_probe" / "samples_all.parquet"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "_probe" / "grade_thresholds.json"))
    args = ap.parse_args()

    df = pd.read_parquet(args.samples)
    print(f"样本总数={len(df)}")

    thresholds = calibrate(df)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(thresholds, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== 阈值 ===")
    for market, pools in thresholds.items():
        for pool, t in pools.items():
            print(f"{market}/{pool} n={t['n']}: "
                  f"SSS>={t['SSS']} SS>={t['SS']} S>={t['S']} A>={t['A']} B>={t['B']}"
                  + (f"  [{t['warning']}]" if "warning" in t else ""))

    print("\n=== 用新阈值回算的分布（%）===")
    print(verify(df, thresholds).to_string(index=False))
    print(f"\n阈值文件: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
