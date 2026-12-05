"""实验 4：用线性模型替代手工加权，看看排序能力是否真的更好。

协议
----
- 三个市场分别建模（市场风格不同）
- 特征：18 项指标得分
- 目标：缩尾后的 R 倍数
- 验证：按标的分 5 组 × 重复 10 次，训练集与测试集不共享标的
- 对比：模型预测排序 vs 现版手工总分排序（同一批测试标的）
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

SRC = Path(os.environ.get("FD_SAMPLES", str(ROOT / "reports" / "_probe" / "samples_detail_full.parquet")))

IND = [
    "A1_structure", "A2_ema", "A3_adx", "A4_mtf",
    "B1_rsi_slope", "B2_extreme", "B3_macd", "B4_volume", "B5_wick", "B6_ema",
    "C1_sr", "C2_distance", "C3_rr",
    "D2_vol", "D3_corr", "E1_funding", "E2_btc", "E3_fg",
]


def fit_ridge(X: np.ndarray, y: np.ndarray, alpha: float = 1.0,
              w: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """加权岭回归（w 为样本权重，默认等权）。"""
    if w is None:
        w = np.ones(len(X))
    w = np.asarray(w, dtype=float)
    sw = w.sum()
    mu = (X * w[:, None]).sum(0) / sw
    var = (((X - mu) ** 2) * w[:, None]).sum(0) / sw
    sd = np.sqrt(var)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    WZ = Z * w[:, None]
    A = Z.T @ WZ + alpha * np.eye(Z.shape[1])
    A[0, 0] -= alpha  # 截距不加正则
    coef = np.linalg.solve(A, WZ.T @ y)
    return coef, mu, sd


def predict(w: np.ndarray, mu: np.ndarray, sd: np.ndarray, X: np.ndarray) -> np.ndarray:
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    return Z @ w


def split_symbols(symbols, k, rng):
    arr = np.array(sorted(symbols))
    rng.shuffle(arr)
    return [list(g) for g in np.array_split(arr, k)]


def main() -> int:
    df = pd.read_parquet(SRC)
    df = df.dropna(subset=IND + ["r_multiple"])
    y_all = df["r_multiple"].clip(-1.5, 5).to_numpy()

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        X_all = sub[IND].to_numpy(dtype=float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()
        symbols = sub["symbol"].unique().tolist()

        rng = np.random.default_rng(42)
        diffs = []
        for _ in range(10):
            groups = split_symbols(symbols, 5, rng)
            for g in groups:
                test_mask = sub["symbol"].isin(g).to_numpy()
                train_mask = ~test_mask
                w, mu, sd = fit_ridge(X_all[train_mask], y[train_mask])
                pred = predict(w, mu, sd, X_all[test_mask])

                test = sub[test_mask].copy()
                test["model"] = pred
                a = top_frac_mean(test, "model")
                b = top_frac_mean(test, "score")
                if not (np.isnan(a) or np.isnan(b)):
                    diffs.append(a - b)

        d = np.array(diffs)
        print(f"[{market}] n_folds={len(d)}  模型-手工 差值均值 {d.mean():+.3f}  "
              f"区间 [{np.percentile(d,10):+.3f}, {np.percentile(d,90):+.3f}]  "
              f"胜率 {(d>0).mean()*100:.1f}%")

        w, mu, sd = fit_ridge(X_all, y)
        coefs = pd.Series(w[1:], index=IND).sort_values()
        print("  系数（标准化后，越大越正向）：")
        print("    " + "  ".join(f"{k}={v:+.3f}" for k, v in coefs.items()))
        print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
