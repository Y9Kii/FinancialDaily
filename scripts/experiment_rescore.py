"""实验 3：离线重算分数，验证 C3 / B2 的修改方向。

思路：总分 = Σ(指标得分 × 权重)，我们已经有 18 项指标明细，
因此在不动生产代码的前提下，可以重算任意权重/改法下的总分，再用评估器比较。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.evaluation import evaluate_variant  # noqa: E402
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


def bell_rr(rr: float, max_score: float = 7.0) -> float:
    """盈亏比钟形：4–6 最优，过高或过低都扣分。"""
    if rr <= 0 or rr < 1.5:
        return 0.0
    if rr < 2:
        return 2.0
    if rr < 3:
        return 4.0
    if rr < 4:
        return 6.0
    if rr <= 6:
        return max_score
    if rr <= 8:
        return 5.0
    if rr <= 10:
        return 3.0
    return 1.0


def total_score(df: pd.DataFrame, c3: pd.Series | None = None,
                b2: pd.Series | None = None) -> pd.Series:
    """按 18 项明细重算总分；可替换 C3/B2。"""
    s = pd.Series(0.0, index=df.index)
    for ind in IND:
        tier_map = np.where(df["pool"] == "range",
                            pd.Series([RANGE_TIER[ind]] * len(df), index=df.index),
                            pd.Series([TREND_TIER[ind]] * len(df), index=df.index))
        w = pd.Series(tier_map, index=df.index).map(TREND_WEIGHTS)
        val = df[ind]
        if ind == "C3_rr" and c3 is not None:
            val = c3
        if ind == "B2_extreme" and b2 is not None:
            val = b2
        s = s + val.fillna(0) * w
    return s.round(2)


def main() -> int:
    df = pd.read_parquet(SRC)

    # 先校验重算是否与生产总分一致
    base = total_score(df)
    corr = np.corrcoef(base, df["score"])[0, 1]
    print(f"重算 vs 生产总分 相关系数 = {corr:.4f}（应接近 1）")

    variants = {
        "baseline": df["score"],
        "C3钟形": total_score(df, c3=df["rr_tp2"].map(bell_rr)),
        "B2归零": total_score(df, b2=pd.Series(0.0, index=df.index)),
        "B2反向": total_score(df, b2=(7.0 - df["B2_extreme"]).clip(lower=0)),
        "C3钟形+B2归零": total_score(df, c3=df["rr_tp2"].map(bell_rr),
                                  b2=pd.Series(0.0, index=df.index)),
        "C3钟形+B2反向": total_score(df, c3=df["rr_tp2"].map(bell_rr),
                                  b2=(7.0 - df["B2_extreme"]).clip(lower=0)),
    }

    print(f"\n{'方案':<18}{'市场':<8}{'Top10均R':>10}{'10%':>8}{'90%':>8}")
    print("-" * 52)
    for name, score in variants.items():
        tmp = df.assign(alt_score=score)
        for market in ["cn", "crypto", "us"]:
            sub = tmp[tmp["market"] == market]
            r = evaluate_variant(sub, lambda d: d, score_col="alt_score", repeats=6)
            print(f"{name:<18}{market:<8}{r['mean']:>10.3f}{r['p10']:>8.3f}{r['p90']:>8.3f}")
        print("-" * 52)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
