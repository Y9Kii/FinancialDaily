"""实验 4b：严格复核模型排序——不缩尾、看胜率、看波动率、看时间切分。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.experiment_model import IND, fit_ridge, predict, split_symbols  # noqa: E402

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"


def top_stats(df: pd.DataFrame, col: str) -> dict:
    k = max(1, int(len(df) * 0.10))
    top = df.nlargest(k, col)
    r = top["r_multiple"]
    return {
        "mean_raw": float(r.mean()),
        "median": float(r.median()),
        "win": float((r > 0).mean() * 100),
        "atr": float(top["atr_pct"].mean()) if "atr_pct" in top else float("nan"),
    }


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        X = sub[IND].to_numpy(dtype=float)
        y = sub["r_multiple"].to_numpy()  # 不缩尾
        symbols = sub["symbol"].unique().tolist()

        rng = np.random.default_rng(7)
        model_stats, base_stats = [], []
        for _ in range(5):
            for g in split_symbols(symbols, 5, rng):
                test_mask = sub["symbol"].isin(g).to_numpy()
                w, mu, sd = fit_ridge(X[~test_mask], y[~test_mask])
                test = sub[test_mask].copy()
                test["model"] = predict(w, mu, sd, X[test_mask])
                model_stats.append(top_stats(test, "model"))
                base_stats.append(top_stats(test, "score"))

        m = pd.DataFrame(model_stats).mean().round(3)
        b = pd.DataFrame(base_stats).mean().round(3)
        print(f"\n[{market}]  Top10% 表现（不缩尾，5 折 × 5 次）")
        print(f"  模型  : 均R {m['mean_raw']:+.3f}  中位 {m['median']:+.3f}  胜率 {m['win']:.1f}%  ATR {m['atr']:.2f}%")
        print(f"  手工  : 均R {b['mean_raw']:+.3f}  中位 {b['median']:+.3f}  胜率 {b['win']:.1f}%  ATR {b['atr']:.2f}%")

        # 时间切分：前 70% 训练，后 30% 验证
        dates = sorted(sub["date"].unique())
        cut = dates[int(len(dates) * 0.7)]
        tr = sub["date"] < cut
        te = ~tr
        if te.sum() > 100:
            w, mu, sd = fit_ridge(X[tr.to_numpy()], y[tr.to_numpy()])
            t2 = sub[te].copy()
            t2["model"] = predict(w, mu, sd, X[te.to_numpy()])
            tm = top_stats(t2, "model")
            tb = top_stats(t2, "score")
            print(f"  时间切分（后 30%）: 模型 {tm['mean_raw']:+.3f} / 手工 {tb['mean_raw']:+.3f}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
