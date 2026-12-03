"""实验 1b：门控阈值网格搜索 + 样本外验证。

规则
----
1. 按时间把样本切成 训练 70% / 验证 30%
2. 在训练集上遍历门槛组合，按「Top10 均 R」挑最优
3. 只把训练集选出的那一组拿到验证集上报告，避免用验证集调参
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
OUT = ROOT / "reports" / "_probe" / "gating_grid.json"

A1_OPTS = [0, 6, 7, 8, 9, 10]
ADX_OPTS = [0, 2, 4, 6]
RR_OPTS = [(0, 99), (2, 6), (3, 8)]


def top10_mean(df: pd.DataFrame) -> tuple[int, float, float]:
    n = len(df)
    if n == 0:
        return 0, 0.0, 0.0
    k = max(1, int(n * 0.10))
    top = df.nlargest(k, "score")
    r = top["r_multiple"].clip(-1.5, 5)
    return n, float(r.mean()), float((top["r_multiple"] > 0).mean() * 100)


def apply_gate(df: pd.DataFrame, a1: float, adx: float, rr: tuple[float, float]) -> pd.DataFrame:
    m = (df["A1_structure"] >= a1) & (df["A3_adx"] >= adx) & df["rr_tp2"].between(rr[0], rr[1])
    return df[m.fillna(False)]


def main() -> int:
    df = pd.read_parquet(SRC)
    df["date"] = pd.to_datetime(df["date"])
    dates = sorted(df["date"].unique())
    cut = dates[int(len(dates) * 0.7)]
    train, test = df[df["date"] < cut], df[df["date"] >= cut]
    print(f"总样本={len(df)}  训练={len(train)}  验证={len(test)}  切点={str(cut)[:10]}\n")

    rows = []
    for a1, adx, rr in itertools.product(A1_OPTS, ADX_OPTS, RR_OPTS):
        sub = apply_gate(train, a1, adx, rr)
        n, mean_r, win = top10_mean(sub)
        if n < 300:
            continue
        rows.append({"A1": a1, "ADX": adx, "RR": f"{rr[0]}-{rr[1]}", "n": n,
                     "top10_mean_r": round(mean_r, 3), "win_rate": round(win, 1)})

    grid = pd.DataFrame(rows).sort_values("top10_mean_r", ascending=False)
    print("=== 训练集 Top10（前 8 组）===")
    print(grid.head(8).to_string(index=False))

    base_n, base_r, base_w = top10_mean(train)
    print(f"\n训练集基线：n={base_n} Top10均R={base_r:.3f} 胜率={base_w:.1f}%")

    best = grid.iloc[0]
    a1 = float(best["A1"])
    adx = float(best["ADX"])
    lo, hi = [float(x) for x in str(best["RR"]).split("-")]
    print(f"\n选中的门槛：A1≥{a1}  ADX≥{adx}  RR∈[{lo},{hi}]")

    print("\n=== 样本外验证 ===")
    for name, d in (("基线", test), ("门控", apply_gate(test, a1, adx, (lo, hi)))):
        n, mean_r, win = top10_mean(d)
        print(f"{name:<4} n={n:<6} Top10均R={mean_r:6.3f}  胜率={win:5.1f}%")

    payload = {
        "cut": str(cut)[:10],
        "train_baseline": {"n": base_n, "top10_mean_r": round(base_r, 3), "win": round(base_w, 1)},
        "best_gate": {"A1": a1, "ADX": adx, "RR": [lo, hi]},
        "grid_top": grid.head(10).to_dict(orient="records"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\n结果: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
