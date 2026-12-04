"""比较 B2 的三种处理方式（与原分数配对）。"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.evaluation import paired_score_compare  # noqa: E402
from scripts.experiment_rescore import bell_rr, total_score  # noqa: E402

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"


def main() -> int:
    df = pd.read_parquet(SRC)
    df["b2_zero"] = total_score(df, b2=pd.Series(0.0, index=df.index))
    df["b2_rev"] = total_score(df, b2=(7.0 - df["B2_extreme"]).clip(lower=0))
    df["c3_bell"] = total_score(df, c3=df["rr_tp2"].map(bell_rr))
    df["combo"] = total_score(df, c3=df["rr_tp2"].map(bell_rr),
                              b2=(7.0 - df["B2_extreme"]).clip(lower=0))

    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market]
        print(f"\n[{market}]")
        for col, label in (("b2_zero", "B2归零"), ("b2_rev", "B2反向"),
                           ("c3_bell", "C3钟形"), ("combo", "C3钟形+B2反向")):
            r = paired_score_compare(sub, col, "score", repeats=10)
            sig = "显著" if r["significant"] else "不显著"
            print(f"  {label:<12} 差值 {r['diff_mean']:+.3f} "
                  f"[{r['diff_p10']:+.3f},{r['diff_p90']:+.3f}] "
                  f"胜率 {r['win_rate']}%  {sig}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
