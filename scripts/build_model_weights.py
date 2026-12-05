"""把线性模型系数转换为可上线的权重与阈值。

输出 JSON：
- weights[market][indicator]：直接乘在指标原始得分上的系数
- intercept[market]
- thresholds[market][pool]：在模型总分上的等级阈值（分位校准）
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.experiment_model import IND, fit_ridge  # noqa: E402

SRC = Path(os.environ.get("FD_SAMPLES", str(ROOT / "reports" / "_probe" / "samples_detail_full.parquet")))
OUT = ROOT / "reports" / "_probe" / "model_scoring.json"

Q = {"SSS": 0.99, "SS": 0.95, "S": 0.80, "A": 0.50, "B": 0.15}


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])
    payload: dict = {"weights": {}, "intercept": {}, "thresholds": {}}

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market]
        X = sub[IND].to_numpy(dtype=float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()
        wgt = sub["uniq_w"].to_numpy(dtype=float) if "uniq_w" in sub.columns else None

        # 过滤近似常数的特征，避免标准化分母趋零把系数炸掉
        keep = X.std(axis=0) > 0.05
        dropped = [IND[i] for i in range(len(IND)) if not keep[i]]
        if dropped:
            print(f"  [跳过近似常数指标] {', '.join(dropped)}")

        w, mu, sd = fit_ridge(X[:, keep], y, alpha=1.0, w=wgt)
        coef = w[1:]
        raw = np.zeros(len(IND))
        raw[keep] = coef / sd
        intercept = float(w[0] - np.sum(coef * mu / sd))

        payload["weights"][market] = {k: round(float(v), 5) for k, v in zip(IND, raw)}
        payload["intercept"][market] = round(intercept, 4)

        total = X @ raw + intercept
        tmp = sub.assign(model_total=total)
        payload["thresholds"][market] = {}
        for pool in ["trend", "range"]:
            g = tmp[tmp["pool"] == pool]["model_total"]
            if len(g) < 100:
                continue
            payload["thresholds"][market][pool] = {
                k: round(float(g.quantile(q)), 3) for k, q in Q.items()
            }

        print(f"[{market}] intercept={intercept:+.2f}  权重前 5：")
        top = sorted(payload["weights"][market].items(), key=lambda kv: -abs(kv[1]))[:5]
        print("   " + "  ".join(f"{k}={v:+.3f}" for k, v in top))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n输出: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
