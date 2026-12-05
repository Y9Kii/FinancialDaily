"""更严格的时间验证：留一季（leave-one-quarter-out）。

训练集排除整个季度，测试集就是那个季度——真正检验「换一段时间还行不行」。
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


def main() -> int:
    df = pd.read_parquet(SRC).dropna(subset=IND + ["r_multiple"])
    df["date"] = pd.to_datetime(df["date"])
    df["quarter"] = df["date"].dt.to_period("Q").astype(str)

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].reset_index(drop=True)
        X = sub[IND].to_numpy(float)
        y = sub["r_multiple"].clip(-1.5, 5).to_numpy()

        print(f"\n[{market}]")
        rows = []
        for q in sorted(sub["quarter"].unique()):
            te = (sub["quarter"] == q).to_numpy()
            tr = ~te
            if tr.sum() < 300 or te.sum() < 100:
                continue
            w, mu, sd = fit_ridge(X[tr], y[tr],
                                  w=sub["uniq_w"].to_numpy()[tr] if "uniq_w" in sub.columns else None)
            t = sub[te].copy()
            t["pred"] = predict(w, mu, sd, X[te])
            rows.append({
                "quarter": q, "n": int(te.sum()),
                "model": round(top_frac_mean(t, "pred"), 3),
                "hand": round(top_frac_mean(t, "hand_total"), 3),
            })
        if not rows:
            print("  样本不足")
            continue
        out = pd.DataFrame(rows)
        out["diff"] = (out["model"] - out["hand"]).round(3)
        print(out.to_string(index=False))
        wins = int((out["diff"] > 0).sum())
        print(f"  模型胜出季度 {wins}/{len(out)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
