"""绘制分数分布与校准阈值，输出 PNG 供报告使用。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "reports" / "_probe" / "score_distribution.png"
MARKETS = {"cn": "A 股", "crypto": "加密", "us": "美股"}


def main() -> int:
    df = pd.read_parquet(ROOT / "reports" / "_probe" / "samples_all.parquet")
    th = json.loads((ROOT / "reports" / "_probe" / "grade_thresholds.json").read_text(encoding="utf-8"))

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
    for ax, (m, name) in zip(axes, MARKETS.items()):
        for pool, color in (("trend", "#3fb950"), ("range", "#d29922")):
            s = df[(df["market"] == m) & (df["pool"] == pool)]["score"]
            if s.empty:
                continue
            ax.hist(s, bins=40, alpha=0.55, label=f"{'趋势' if pool == 'trend' else '震荡'} n={len(s)}", color=color)
            t = th.get(m, {}).get(pool)
            if t:
                for grade, ls in (("SSS", "-"), ("SS", "--"), ("S", ":")):
                    ax.axvline(t[grade], color=color, linestyle=ls, linewidth=1)
        ax.set_title(f"{name}（竖线：SSS/SS/S 阈值）")
        ax.set_xlabel("score")
        ax.legend(fontsize=8)
    axes[0].set_ylabel("样本数")
    fig.suptitle("回测评分分布与校准阈值（12,437 条样本）")
    fig.tight_layout()
    fig.savefig(OUT, dpi=130)
    print(f"saved: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
