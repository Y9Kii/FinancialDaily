"""实验 2：三种评级方式的稳定性对比。

A. 绝对阈值（现状）
B. 当日横截面排名（每天按分数排名切档）
D. 滚动窗口阈值（用过去 60 天的分数分布定当天的线）

评价：
- 每日 SSS 占比的波动（越稳越好）
- SSS 组的实际收益
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.modules.opportunities.scoring.shared import GRADE_THRESHOLDS  # noqa: E402

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
OUT = ROOT / "reports" / "_probe" / "grade_scheme.json"

Q = {"SSS": 0.99, "SS": 0.95, "S": 0.80, "A": 0.50, "B": 0.15}


def grade_absolute(df: pd.DataFrame) -> pd.Series:
    def one(row):
        t = GRADE_THRESHOLDS.get(row["market"], GRADE_THRESHOLDS["crypto"]).get(row["pool"], {})
        s = row["score"]
        for g in ("SSS", "SS", "S", "A", "B"):
            if g in t and s >= t[g]:
                return g
        return "C"
    return df.apply(one, axis=1)


def grade_rank(df: pd.DataFrame) -> pd.Series:
    """当日同市场同池内按分数排名切档。"""
    def one(g: pd.DataFrame) -> pd.Series:
        n = len(g)
        order = g["score"].rank(ascending=False, method="first")
        pct = order / max(n, 1)
        return pd.cut(pct, bins=[0, 0.01, 0.05, 0.20, 0.50, 0.85, 1.01],
                      labels=["SSS", "SS", "S", "A", "B", "C"], right=True)
    return df.groupby(["market", "pool", "date"], group_keys=False).apply(one)


def grade_rolling(df: pd.DataFrame, window_days: int = 60) -> pd.Series:
    """用过去 window 天的分数分布定当天阈值；历史不足则用绝对阈值。"""
    out = pd.Series("C", index=df.index)
    for (m, p), g in df.groupby(["market", "pool"]):
        dates = sorted(g["date"].unique())
        for i, d in enumerate(dates):
            today = g[g["date"] == d]
            lo = max(0, i - window_days)
            hist = g[g["date"].isin(dates[lo:i])]["score"]
            if len(hist) >= 300:
                t = {k: float(hist.quantile(q)) for k, q in Q.items()}
            else:
                t = GRADE_THRESHOLDS.get(m, GRADE_THRESHOLDS["crypto"]).get(p, {})
            s = today["score"]
            gr = pd.Series("C", index=today.index)
            for name in ("B", "A", "S", "SS", "SSS"):
                if name in t:
                    gr[s >= t[name]] = name
            out.loc[today.index] = gr
    return out


def summarize(df: pd.DataFrame, col: str, label: str) -> dict:
    daily = df.groupby(["market", "date"]).apply(
        lambda g: pd.Series({
            "n": len(g),
            "sss": int((g[col] == "SSS").sum()),
            "share": float((g[col] == "SSS").mean() * 100),
        }), include_groups=False,
    ).reset_index()
    sss = df[df[col] == "SSS"]
    return {
        "scheme": label,
        "days": int(len(daily)),
        "sss_total": int(len(sss)),
        "daily_share_mean": round(float(daily["share"].mean()), 2),
        "daily_share_std": round(float(daily["share"].std()), 2),
        "daily_share_max": round(float(daily["share"].max()), 2),
        "sss_mean_r": round(float(sss["r_multiple"].clip(-1.5, 5).mean()), 3) if len(sss) else None,
        "sss_win": round(float((sss["r_multiple"] > 0).mean() * 100), 1) if len(sss) else None,
    }


def main() -> int:
    df = pd.read_parquet(SRC)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    print(f"样本={len(df)}  天数={df['date'].nunique()}\n")

    df["g_abs"] = grade_absolute(df)
    df["g_rank"] = grade_rank(df)
    df["g_roll"] = grade_rolling(df)

    rows = [
        summarize(df, "g_abs", "A 绝对阈值（现状）"),
        summarize(df, "g_rank", "B 当日排名"),
        summarize(df, "g_roll", "D 滚动窗口(60天)"),
    ]
    print(pd.DataFrame(rows).to_string(index=False))

    # 分市场看滚动方案
    print("\n=== 滚动方案分市场 ===")
    for m in sorted(df["market"].unique()):
        sub = df[df["market"] == m]
        s = summarize(sub, "g_roll", m)
        print(f"{m}: 日均SSS占比={s['daily_share_mean']}% (std {s['daily_share_std']}), "
              f"SSS均R={s['sss_mean_r']}, 胜率={s['sss_win']}%")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n结果: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
