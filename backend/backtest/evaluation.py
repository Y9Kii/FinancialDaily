"""统一的方案对比评估器。

原则
----
1. **三个市场独立评估**，不做跨市场比较
2. **按标的随机分组**（同一标的不会同时出现在训练与测试）
3. **重复多次**（不同随机种子），报告分布而不是单点
4. **配对比较**：两个方案在同一测试集上比，看差值是否稳定为正

用法见 scripts/evaluate_rules.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_SCORE = "score"
TOP_FRAC = 0.10


def top_frac_mean(df: pd.DataFrame, score_col: str = DEFAULT_SCORE,
                  frac: float = TOP_FRAC) -> float:
    """按分数取前 frac，返回缩尾后的平均 R。"""
    if df is None or len(df) == 0:
        return float("nan")
    k = max(1, int(len(df) * frac))
    top = df.nlargest(k, score_col)
    return float(top["r_multiple"].clip(-1.5, 5).mean())


def split_symbols(symbols: list[str], k: int, rng: np.random.Generator) -> list[list[str]]:
    arr = np.array(sorted(symbols))
    rng.shuffle(arr)
    return [list(g) for g in np.array_split(arr, k)]


def paired_compare(
    df: pd.DataFrame,
    variant_a,
    variant_b,
    k: int = 5,
    repeats: int = 10,
    score_col: str = DEFAULT_SCORE,
    seed: int = 42,
) -> dict:
    """在同一批测试标的上，比较两个筛选方案。

    variant_a / variant_b 都是 `df -> df` 的筛选函数。
    """
    symbols = df["symbol"].unique().tolist()
    rng = np.random.default_rng(seed)

    diffs, a_vals, b_vals = [], [], []
    for _ in range(repeats):
        groups = split_symbols(symbols, k, rng)
        for i in range(k):
            test = df[df["symbol"].isin(groups[i])]
            a = top_frac_mean(variant_a(test), score_col)
            b = top_frac_mean(variant_b(test), score_col)
            if np.isnan(a) or np.isnan(b):
                continue
            a_vals.append(a)
            b_vals.append(b)
            diffs.append(a - b)

    if not diffs:
        return {"n": 0}

    d = np.array(diffs)
    return {
        "n": len(d),
        "a_mean": round(float(np.mean(a_vals)), 3),
        "b_mean": round(float(np.mean(b_vals)), 3),
        "diff_mean": round(float(d.mean()), 3),
        "diff_p10": round(float(np.percentile(d, 10)), 3),
        "diff_p90": round(float(np.percentile(d, 90)), 3),
        "win_rate": round(float((d > 0).mean() * 100), 1),
        "significant": bool(np.percentile(d, 10) > 0 or np.percentile(d, 90) < 0),
    }


def paired_score_compare(df: pd.DataFrame, score_a: str, score_b: str,
                         k: int = 5, repeats: int = 10,
                         frac: float = TOP_FRAC, seed: int = 42) -> dict:
    """同一测试集上，比较两个**分数列**（而不是两个筛选函数）。"""
    symbols = df["symbol"].unique().tolist()
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(repeats):
        groups = split_symbols(symbols, k, rng)
        for g in groups:
            test = df[df["symbol"].isin(g)]
            a = top_frac_mean(test, score_a, frac)
            b = top_frac_mean(test, score_b, frac)
            if np.isnan(a) or np.isnan(b):
                continue
            diffs.append(a - b)
    if not diffs:
        return {"n": 0}
    d = np.array(diffs)
    return {
        "n": len(d),
        "diff_mean": round(float(d.mean()), 3),
        "diff_p10": round(float(np.percentile(d, 10)), 3),
        "diff_p90": round(float(np.percentile(d, 90)), 3),
        "win_rate": round(float((d > 0).mean() * 100), 1),
        "significant": bool(np.percentile(d, 10) > 0 or np.percentile(d, 90) < 0),
    }


def evaluate_variant(df: pd.DataFrame, variant, k: int = 5, repeats: int = 10,
                     score_col: str = DEFAULT_SCORE, seed: int = 42) -> dict:
    """单个方案的分布（不做配对）。"""
    symbols = df["symbol"].unique().tolist()
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(repeats):
        groups = split_symbols(symbols, k, rng)
        for g in groups:
            v = top_frac_mean(variant(df[df["symbol"].isin(g)]), score_col)
            if not np.isnan(v):
                vals.append(v)
    if not vals:
        return {"n": 0}
    v = np.array(vals)
    return {
        "n": len(v),
        "mean": round(float(v.mean()), 3),
        "p10": round(float(np.percentile(v, 10)), 3),
        "p90": round(float(np.percentile(v, 90)), 3),
    }


def time_split(df: pd.DataFrame, variant, ratio: float = 0.7,
               score_col: str = DEFAULT_SCORE) -> dict:
    """时间维度：前 ratio 训练期 vs 之后的表现（仅作稳定性参考）。"""
    dates = sorted(df["date"].unique())
    cut = dates[int(len(dates) * ratio)]
    train = df[df["date"] < cut]
    test = df[df["date"] >= cut]
    return {
        "cut": cut,
        "train": round(top_frac_mean(variant(train), score_col), 3),
        "test": round(top_frac_mean(variant(test), score_col), 3),
    }
