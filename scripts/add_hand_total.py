"""给样本表补一列 hand_total（按手工 S/A/B/C 权重重算的总分）。

背景：crypto 的样本是在「模型评分」上线后重跑的，score 列存的是模型总分；
cn/us 的 score 是手工总分。为了公平比较，统一重算一列手工总分。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.modules.opportunities.scoring.shared import (  # noqa: E402
    RANGE_TIER, TREND_TIER, TREND_WEIGHTS,
)

SRC = Path(os.environ.get("FD_SAMPLES", str(ROOT / "reports" / "_probe" / "samples_detail_full.parquet")))
IND = [
    "A1_structure", "A2_ema", "A3_adx", "A4_mtf",
    "B1_rsi_slope", "B2_extreme", "B3_macd", "B4_volume", "B5_wick", "B6_ema",
    "C1_sr", "C2_distance", "C3_rr",
    "D2_vol", "D3_corr", "E1_funding", "E2_btc", "E3_fg",
]


def main() -> int:
    df = pd.read_parquet(SRC)
    total = pd.Series(0.0, index=df.index)
    for ind in IND:
        tier = df["pool"].map(lambda p: RANGE_TIER[ind] if p == "range" else TREND_TIER[ind])
        total += df[ind].fillna(0) * tier.map(TREND_WEIGHTS)
    df["hand_total"] = total.round(2)
    df.to_parquet(SRC, index=False)

    for m, g in df.groupby("market"):
        print(f"{m}: n={len(g)}  hand_total 均值 {g['hand_total'].mean():.1f}  "
              f"score 均值 {g['score'].mean():.1f}  相关 {g['score'].corr(g['hand_total']):.3f}")
    print(f"已写回: {SRC}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
