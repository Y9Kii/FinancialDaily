"""严格前推验证：多窗口 + 隔离带（embargo）。

协议
----
- 把时间切成 4 个测试窗口（覆盖数据后 60%）
- 每个窗口只用「窗口开始前、再往前 10 个交易日」的数据训练
- 测试窗口内完全不参与训练
- 对比：模型 / 手工 / 随机
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.evaluation import top_frac_mean  # noqa: E402
from scripts.experiment_model import IND, fit_ridge, predict  # noqa: E402

SRC = Path(os.environ.get("FD_SAMPLES", str(ROOT / "reports" / "_probe" / "samples_detail_full.parquet")))
EMBARGO = 10  # 交易日
N_WINDOWS = 4


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])
    df["date"] = pd.to_datetime(df["date"])

    summary = []
    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        X = sub[IND].to_numpy(float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()
        dates = np.array(sorted(sub["date"].unique()))

        n = len(dates)
        first_test = int(n * 0.4)
        bounds = np.linspace(first_test, n, N_WINDOWS + 1).astype(int)

        print(f"\n{'='*64}\n[{market}] 共 {n} 个交易日，测试窗口 {N_WINDOWS} 个")
        print(f"{'窗口':<22}{'训练n':>7}{'测试n':>7}{'模型':>8}{'手工':>8}{'随机':>8}")

        rows = []
        for w in range(N_WINDOWS):
            te_start = dates[bounds[w]]
            te_end = dates[min(bounds[w + 1] - 1, n - 1)]
            te = ((sub["date"] >= te_start) & (sub["date"] <= te_end)).to_numpy()
            tr = (sub["date"] < te_start).to_numpy().copy()

            # 隔离带：训练集末尾砍掉 EMBARGO 个交易日
            idx = int(np.searchsorted(dates, te_start))
            if idx - EMBARGO <= 0:
                continue
            cutoff = dates[idx - EMBARGO]
            tr &= (sub["date"] <= cutoff).to_numpy()

            if tr.sum() < 300 or te.sum() < 100:
                continue

            wgt, mu, sd = fit_ridge(X[tr], y[tr],
                                    w=sub["uniq_w"].to_numpy()[tr] if "uniq_w" in sub.columns else None)
            t = sub[te].copy()
            t["pred"] = predict(wgt, mu, sd, X[te])
            rng = np.random.default_rng(0)
            t["rand"] = rng.random(len(t))

            m = top_frac_mean(t, "pred")
            h = top_frac_mean(t, "hand_total")
            r = top_frac_mean(t, "rand")
            rows.append({"w": w + 1, "start": str(te_start)[:10], "end": str(te_end)[:10],
                         "train": int(tr.sum()), "test": int(te.sum()),
                         "model": m, "hand": h, "rand": r})
            print(f"W{w+1} {str(te_start)[:10]}~{str(te_end)[:10]}"
                  f"{tr.sum():>7}{te.sum():>7}{m:>8.3f}{h:>8.3f}{r:>8.3f}")

        if not rows:
            print("  样本不足")
            continue
        d = np.array([x["model"] - x["hand"] for x in rows])
        wins = int((d > 0).sum())
        print(f"  模型胜 {wins}/{len(rows)}  平均差值 {d.mean():+.3f}  "
              f"区间 [{np.percentile(d,10):+.3f}, {np.percentile(d,90):+.3f}]")
        summary.append({"market": market, "wins": wins, "n": len(rows), "mean_diff": d.mean()})

    print("\n=== 汇总 ===")
    for s in summary:
        verdict = "[保留]" if s["wins"] >= 3 and s["mean_diff"] > 0.2 else (
            "[收缩]" if s["wins"] >= 2 and s["mean_diff"] > 0 else "[退回手工]")
        print(f"{s['market']:<8} {s['wins']}/{s['n']} 窗口胜出, 平均差值 {s['mean_diff']:+.3f}  → {verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
