"""最严格的前推检验：只用 2025 训练，用 2026 全年测试。"""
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
CUT = "2026-01-01"


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])
    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        tr = (sub["date"] < CUT).to_numpy()
        te = ~tr
        if tr.sum() < 200 or te.sum() < 100:
            print(f"[{market}] 样本不足，跳过")
            continue

        X = sub[IND].to_numpy(float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()
        w, mu, sd = fit_ridge(X[tr], y[tr],
                              w=sub["uniq_w"].to_numpy()[tr] if "uniq_w" in sub.columns else None)
        t = sub[te].copy()
        t["model"] = predict(w, mu, sd, X[te])

        m = top_frac_mean(t, "model")
        b = top_frac_mean(t, "hand_total")

        k = max(1, int(len(t) * 0.10))
        top_m = t.nlargest(k, "model")["r_multiple"]
        top_b = t.nlargest(k, "score")["r_multiple"]
        print(f"[{market}] 训练 {tr.sum()} / 测试 {te.sum()}  "
              f"Top10 均 R：模型 {m:+.3f}（胜率 {(top_m>0).mean()*100:.1f}%） "
              f"手工 {b:+.3f}（胜率 {(top_b>0).mean()*100:.1f}%）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
