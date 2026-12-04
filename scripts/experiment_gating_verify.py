"""实验 1c：分市场门槛 + 滚动验证。

1) 分市场：每个市场单独做网格，看最优门槛是否不同
2) 滚动验证：按时间切 4 段，前段训练、后段验证，做 3 折
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports" / "_probe" / "samples_detail_full.parquet"
OUT = ROOT / "reports" / "_probe" / "gating_verify.json"

A1_OPTS = [0, 8, 9, 10, 11]
ADX_OPTS = [0, 4, 6]
RR_OPTS = [(0, 99), (2, 6)]
MIN_N = 300


def top10(df: pd.DataFrame):
    n = len(df)
    if n == 0:
        return 0, 0.0, 0.0
    k = max(1, int(n * 0.10))
    top = df.nlargest(k, "score")
    r = top["r_multiple"].clip(-1.5, 5)
    return n, float(r.mean()), float((top["r_multiple"] > 0).mean() * 100)


def gate(df, a1, adx, rr):
    m = (df["A1_structure"] >= a1) & (df["A3_adx"] >= adx) & df["rr_tp2"].between(*rr)
    return df[m.fillna(False)]


def search(train):
    best = None
    for a1, adx, rr in itertools.product(A1_OPTS, ADX_OPTS, RR_OPTS):
        sub = gate(train, a1, adx, rr)
        n, mean_r, win = top10(sub)
        if n < MIN_N:
            continue
        if best is None or mean_r > best["top10_mean_r"]:
            best = {"A1": a1, "ADX": adx, "RR": f"{rr[0]}-{rr[1]}", "n": n,
                    "top10_mean_r": round(mean_r, 3), "win": round(win, 1), "_rr": rr}
    return best


def main() -> int:
    df = pd.read_parquet(SRC)
    df["date"] = pd.to_datetime(df["date"])
    result: dict = {}

    # ---------- 1) 分市场 ----------
    print("=== 1) 分市场最优门槛（训练 70% / 验证 30%）===")
    per_market = {}
    for market in ["cn", "crypto", "us"]:
        sub = df[df["market"] == market].sort_values("date")
        dates = sorted(sub["date"].unique())
        cut = dates[int(len(dates) * 0.7)]
        train, test = sub[sub["date"] < cut], sub[sub["date"] >= cut]
        best = search(train)
        if not best:
            continue
        g = gate(test, best["A1"], best["ADX"], best["_rr"])
        bn, br, bw = top10(test)
        gn, gr, gw = top10(g)
        row = {
            "gate": f"A1>={best['A1']} ADX>={best['ADX']} RR {best['RR']}",
            "train_top10": best["top10_mean_r"],
            "test_n": gn, "test_top10": round(gr, 3), "test_win": round(gw, 1),
            "baseline_n": bn, "baseline_top10": round(br, 3), "baseline_win": round(bw, 1),
        }
        per_market[market] = row
        print(f"\n[{market}] 选中 {row['gate']}")
        print(f"  验证集 基线: n={bn} R={br:.3f} 胜率={bw:.1f}%")
        print(f"  验证集 门控: n={gn} R={gr:.3f} 胜率={gw:.1f}%")
    result["per_market"] = per_market

    # ---------- 2) 滚动验证 ----------
    print("\n=== 2) 滚动验证（4 段，3 折）===")
    s = df.sort_values("date")
    dates = sorted(s["date"].unique())
    seg = len(dates) // 4
    folds = []
    for k in range(1, 4):
        train_end = dates[seg * k - 1]
        test_end = dates[min(seg * (k + 1) - 1, len(dates) - 1)]
        train = s[s["date"] <= train_end]
        test = s[(s["date"] > train_end) & (s["date"] <= test_end)]
        if len(test) < 200:
            continue
        best = search(train)
        if not best:
            continue
        g = gate(test, best["A1"], best["ADX"], best["_rr"])
        bn, br, bw = top10(test)
        gn, gr, gw = top10(g)
        folds.append({
            "fold": k,
            "test_range": f"{str(train_end)[:10]} ~ {str(test_end)[:10]}",
            "gate": f"A1>={best['A1']} ADX>={best['ADX']} RR {best['RR']}",
            "n": gn, "gated_top10": round(gr, 3), "gated_win": round(gw, 1),
            "baseline_top10": round(br, 3), "baseline_win": round(bw, 1),
        })
        print(f"折{k} {folds[-1]['test_range']} {folds[-1]['gate']}: "
              f"基线 {br:.3f} → 门控 {gr:.3f} (n={gn})")
    result["walk_forward"] = folds

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\n结果: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
