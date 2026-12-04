"""模型稳定性诊断：回答「权重是不是过拟合」。

四项检查
--------
1. 训练集 vs 测试集相关性的落差（过拟合的直接表现）
2. 系数的 bootstrap 稳定性（换一批标的，权重会不会翻脸）
3. 标签打乱测试（把结果随机打乱后，模型应该失效）
4. 正则强度敏感性（alpha 变化时表现是否稳定）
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


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])
    rng = np.random.default_rng(2026)

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        X = sub[IND].to_numpy(float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()
        symbols = sub["symbol"].unique().tolist()
        print(f"\n{'='*66}\n[{market}]  样本 {len(sub)}  标的 {len(symbols)}")

        # 1) 过拟合落差
        w, mu, sd = fit_ridge(X, y)
        in_corr = corr(predict(w, mu, sd, X), y)
        oof_pred = np.zeros(len(sub))
        for g in split_symbols(symbols, 5, np.random.default_rng(1)):
            te = sub["symbol"].isin(g).to_numpy()
            wf, muf, sdf = fit_ridge(X[~te], y[~te])
            oof_pred[te] = predict(wf, muf, sdf, X[te])
        out_corr = corr(oof_pred, y)
        print(f"1) 相关性：训练集 {in_corr:.4f} → 测试集 {out_corr:.4f}  "
              f"落差 {in_corr-out_corr:.4f}")

        # 2) 系数 bootstrap（按标的重采样）
        coefs = []
        for _ in range(200):
            pick = rng.choice(symbols, size=len(symbols), replace=True)
            mask = sub["symbol"].isin(pick).to_numpy()
            wb, _, _ = fit_ridge(X[mask], y[mask])
            coefs.append(wb[1:])
        C = np.array(coefs)
        base = w[1:]
        flip = (np.sign(C) != np.sign(base)).mean(0)
        cv = C.std(0) / (np.abs(base) + 1e-9)
        print("2) 系数稳定性（变动系数越大越不稳）")
        for i in np.argsort(-np.abs(base))[:6]:
            print(f"   {IND[i]:<14} 系数 {base[i]:+.3f}  标准差 {C[:,i].std():.3f}  "
                  f"符号翻转率 {flip[i]*100:.0f}%  相对波动 {cv[i]:.2f}")

        # 3) 标签打乱
        base_scores = []
        for _ in range(10):
            for g in split_symbols(symbols, 5, np.random.default_rng(3)):
                te = sub["symbol"].isin(g).to_numpy()
                wf, muf, sdf = fit_ridge(X[~te], y[~te])
                t = sub[te].copy()
                t["pred"] = predict(wf, muf, sdf, X[te])
                base_scores.append(top_frac_mean(t, "pred"))
        perm_scores = []
        for _ in range(5):
            yp = rng.permutation(y)
            for g in split_symbols(symbols, 5, np.random.default_rng(4)):
                te = sub["symbol"].isin(g).to_numpy()
                wf, muf, sdf = fit_ridge(X[~te], yp[~te])
                t = sub[te].copy()
                t["pred"] = predict(wf, muf, sdf, X[te])
                perm_scores.append(top_frac_mean(t, "pred"))
        print(f"3) Top10 均 R：正常标签 {np.mean(base_scores):+.3f}  "
              f"打乱标签 {np.mean(perm_scores):+.3f}（应接近 0）")

        # 4) alpha 敏感度
        print("4) 正则强度（alpha）敏感度")
        for alpha in (0.1, 1.0, 10.0, 100.0):
            vals = []
            for _ in range(5):
                for g in split_symbols(symbols, 5, np.random.default_rng(5)):
                    te = sub["symbol"].isin(g).to_numpy()
                    wf, muf, sdf = fit_ridge(X[~te], y[~te], alpha=alpha)
                    t = sub[te].copy()
                    t["pred"] = predict(wf, muf, sdf, X[te])
                    vals.append(top_frac_mean(t, "pred"))
            print(f"   alpha={alpha:<6} Top10 均 R = {np.mean(vals):+.3f}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
