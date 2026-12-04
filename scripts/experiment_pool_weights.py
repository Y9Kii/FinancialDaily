"""结构实验：分池权重 vs 单套权重。

现在模型按市场拟合一套权重，趋势池/震荡池共用；
旧版是按池设 S/A/B/C 等级。这里验证「分池拟合」是否更好。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.evaluation import top_frac_mean  # noqa: E402
from scripts.experiment_model import IND, fit_ridge, predict, split_symbols  # noqa: E402

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        X = sub[IND].to_numpy(float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()
        pool = sub["pool"].to_numpy()
        symbols = sub["symbol"].unique().tolist()

        diffs_pool_vs_global = []
        pool_scores, global_scores, hand_scores = [], [], []

        rng = np.random.default_rng(11)
        for _ in range(5):
            for g in split_symbols(symbols, 5, rng):
                te = sub["symbol"].isin(g).to_numpy()
                tr = ~te
                t = sub[te].copy()

                # 单套（按市场）
                w, mu, sd = fit_ridge(X[tr], y[tr])
                t["global"] = predict(w, mu, sd, X[te])

                # 分池
                pred = np.full(te.sum(), np.nan)
                for p in ("trend", "range"):
                    tr_p = tr & (pool == p)
                    te_p = te & (pool == p)
                    if tr_p.sum() < 200 or te_p.sum() < 20:
                        continue
                    wp, mup, sdp = fit_ridge(X[tr_p], y[tr_p])
                    pred[te_p[te]] = predict(wp, mup, sdp, X[te_p])
                t["pool_model"] = pred

                a = top_frac_mean(t.dropna(subset=["pool_model"]), "pool_model")
                b = top_frac_mean(t.dropna(subset=["pool_model"]), "global")
                if not (np.isnan(a) or np.isnan(b)):
                    diffs_pool_vs_global.append(a - b)
                pool_scores.append(a)
                global_scores.append(b)
                hand_scores.append(top_frac_mean(t, "score"))

        d = np.array(diffs_pool_vs_global)
        print(f"[{market}] 分池 {np.mean(pool_scores):+.3f}  "
              f"单套 {np.mean(global_scores):+.3f}  手工 {np.mean(hand_scores):+.3f}")
        print(f"   分池-单套 差值 {d.mean():+.3f} "
              f"[{np.percentile(d,10):+.3f},{np.percentile(d,90):+.3f}] "
              f"胜率 {(d>0).mean()*100:.0f}%")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
