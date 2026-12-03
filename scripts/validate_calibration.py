"""校准结果验证：样本外检验 + 分级收益单调性。

用法：
    python scripts/validate_calibration.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SAMPLES = ROOT / "reports" / "_probe" / "samples_all.parquet"
THRESH = ROOT / "reports" / "_probe" / "grade_thresholds.json"

ORDER = ["SSS", "SS", "S", "A", "B", "C"]
QS = {"SSS": 0.99, "SS": 0.95, "S": 0.80, "A": 0.50, "B": 0.15}


def assign(scores: pd.Series, t: dict) -> pd.Series:
    bins = [-np.inf, t["B"], t["A"], t["S"], t["SS"], t["SSS"], np.inf]
    return pd.cut(scores, bins=bins, labels=["C", "B", "A", "S", "SS", "SSS"])


def main() -> int:
    df = pd.read_parquet(SAMPLES)
    thresholds = json.loads(THRESH.read_text(encoding="utf-8"))

    # 1) 全样本回算（必然吻合，仅作基线）
    df["grade_cal"] = ""
    for (m, p), g in df.groupby(["market", "pool"]):
        if m in thresholds and p in thresholds[m]:
            df.loc[g.index, "grade_cal"] = assign(g["score"], thresholds[m][p]).astype(str)

    print("=== 1) 全样本分布（校准后）===")
    print(pd.crosstab(df["market"], df["grade_cal"], normalize="index").round(3).mul(100).to_string())

    # 2) 样本外：前 70% 日期校准，后 30% 验证
    dates = sorted(df["date"].unique())
    cut = dates[int(len(dates) * 0.7)]
    train, test = df[df["date"] < cut], df[df["date"] >= cut]
    print(f"\n=== 2) 样本外检验（训练 {len(train)} / 验证 {len(test)}，切点 {cut}）===")

    rows = []
    for (m, p), g in train.groupby(["market", "pool"]):
        if m not in thresholds or p not in thresholds[m]:
            continue
        t = {k: float(g["score"].quantile(q)) for k, q in QS.items()}
        sub = test[(test["market"] == m) & (test["pool"] == p)]
        if sub.empty:
            continue
        dist = assign(sub["score"], t).value_counts(normalize=True).mul(100).round(2)
        rows.append({"market": m, "pool": p, "n_train": len(g), "n_test": len(sub),
                     **{k: float(dist.get(k, 0)) for k in ORDER}})
    if rows:
        print(pd.DataFrame(rows).to_string(index=False))

    # 3) 分级收益单调性
    print("\n=== 3) 校准后各等级的收益表现 ===")
    stats = df.groupby("grade_cal")["r_multiple"].agg(
        n="count", mean_r="mean", median_r="median",
        win_rate=lambda s: float((s > 0).mean() * 100),
    ).reindex(ORDER).round(3)
    print(stats.to_string())

    print("\n=== 4) 分市场 ===")
    for m in sorted(df["market"].unique()):
        sub = df[df["market"] == m]
        s = sub.groupby("grade_cal")["r_multiple"].agg(n="count", mean_r="mean").reindex(ORDER).round(3)
        print(f"\n[{m}]")
        print(s.to_string())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
