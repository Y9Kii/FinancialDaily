"""用当前样本重算「手工权重」下各市场的等级阈值（分位校准）。"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.modules.opportunities.scoring.shared import (  # noqa: E402
    RANGE_TIER, TREND_TIER, TREND_WEIGHTS,
)

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
IND = [
    "A1_structure", "A2_ema", "A3_adx", "A4_mtf",
    "B1_rsi_slope", "B2_extreme", "B3_macd", "B4_volume", "B5_wick", "B6_ema",
    "C1_sr", "C2_distance", "C3_rr",
    "D2_vol", "D3_corr", "E1_funding", "E2_btc", "E3_fg",
]
Q = {"SSS": 0.99, "SS": 0.95, "S": 0.80, "A": 0.50, "B": 0.15}


def main() -> int:
    df = pd.read_parquet(SRC)
    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].copy()
        total = pd.Series(0.0, index=sub.index)
        for ind in IND:
            tier = sub["pool"].map(lambda p: RANGE_TIER[ind] if p == "range" else TREND_TIER[ind])
            total += sub[ind].fillna(0) * tier.map(TREND_WEIGHTS)
        sub["hand_total"] = total
        print(f"\n[{market}] n={len(sub)}")
        for pool in ["trend", "range"]:
            g = sub[sub["pool"] == pool]["hand_total"]
            if len(g) < 100:
                continue
            t = {k: round(float(g.quantile(q)), 1) for k, q in Q.items()}
            print(f"  {pool}: n={len(g)} " + " ".join(f"{k}={v}" for k, v in t.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
