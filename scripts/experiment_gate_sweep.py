"""实验 1e：不同松紧程度的硬门槛对比。"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
GATES = [(0, 0), (8, 4), (9, 4), (8, 6), (9, 6), (10, 6), (10, 4)]


def top10(d: pd.DataFrame):
    n = len(d)
    if n == 0:
        return 0.0
    k = max(1, int(n * 0.1))
    return float(d.nlargest(k, "score")["r_multiple"].clip(-1.5, 5).mean())


def main() -> int:
    df = pd.read_parquet(SRC)
    df["date"] = pd.to_datetime(df["date"])
    s = df.sort_values("date")
    dates = sorted(s["date"].unique())
    seg = len(dates) // 4
    folds = [(dates[seg * k - 1], dates[min(seg * (k + 1) - 1, len(dates) - 1)]) for k in range(1, 4)]

    header = f"{'gate':<16}{'keep%':>7}{'overall':>9}{'fold1':>8}{'fold2':>8}{'fold3':>8}"
    print(header)
    print("-" * len(header))
    for a1, adx in GATES:
        sub = df[(df["A1_structure"] >= a1) & (df["A3_adx"] >= adx)]
        vals = []
        for lo, hi in folds:
            vals.append(top10(sub[(sub["date"] > lo) & (sub["date"] <= hi)]))
        print(f"A1>={a1},ADX>={adx}".ljust(16)
              + f"{len(sub)/len(df)*100:7.1f}{top10(sub):9.3f}"
              + "".join(f"{v:8.3f}" for v in vals))
    print("-" * len(header))
    print(f"{'baseline':<16}{100.0:7.1f}{top10(df):9.3f}"
          + "".join(f"{top10(df[(df['date'] > lo) & (df['date'] <= hi)]):8.3f}" for lo, hi in folds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
