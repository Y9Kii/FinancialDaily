"""用统一评估器对比几个筛选方案。

用法：
    python scripts/evaluate_rules.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.evaluation import evaluate_variant, paired_compare, time_split  # noqa: E402

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"

VARIANTS = {
    "baseline（不筛）": lambda d: d,
    "gate8（结构≥8+ADX≥4）": lambda d: d[(d["A1_structure"] >= 8) & (d["A3_adx"] >= 4)],
    "gate10（结构≥10+ADX≥6）": lambda d: d[(d["A1_structure"] >= 10) & (d["A3_adx"] >= 6)],
}


def main() -> int:
    df = pd.read_parquet(SRC)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market]
        print(f"\n{'='*72}\n市场：{market}  （{sub['symbol'].nunique()} 标的，{len(sub)} 样本）\n")

        print("【单方案分布】5 折 × 10 次重复")
        for name, fn in VARIANTS.items():
            r = evaluate_variant(sub, fn)
            print(f"  {name:<22} 均值 {r.get('mean')}  10%~90% [{r.get('p10')}, {r.get('p90')}]")

        print("\n【配对比较】同一测试标的，胜率=方案A更好的次数占比")
        for name, fn in VARIANTS.items():
            if name.startswith("baseline"):
                continue
            r = paired_compare(sub, fn, VARIANTS["baseline（不筛）"])
            sig = "✅ 显著" if r.get("significant") else "—"
            print(f"  {name:<22} 差值 {r['diff_mean']:+.3f}  "
                  f"区间 [{r['diff_p10']:+.3f}, {r['diff_p90']:+.3f}]  "
                  f"胜率 {r['win_rate']}%  {sig}")

        print("\n【时间稳定性】前 70% / 后 30%")
        for name, fn in VARIANTS.items():
            t = time_split(sub, fn)
            print(f"  {name:<22} {t['train']} → {t['test']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
