"""生成回测样本：回放 + 前向撮合。

用法：
    python scripts/replay_samples.py --markets crypto,us,cn --every 5 --limit-dates 10
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.dataset import DATA_DIR  # noqa: E402
from backend.backtest.forward import simulate  # noqa: E402
from backend.backtest.replay import COST_RATE, forward_bars, replay_symbol, sample_dates  # noqa: E402

DEFAULT_SYMBOLS = {"crypto": ["BTC"], "us": ["AAPL"], "cn": ["sh.600000"]}


def load_frames(market: str, symbol: str) -> dict[str, pd.DataFrame]:
    out = {}
    for tf in ("1d", "4h", "1h"):
        p = DATA_DIR / market / symbol / f"{tf}.parquet"
        if p.exists():
            out[tf] = pd.read_parquet(p)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--markets", default="crypto,us,cn")
    ap.add_argument("--symbols", default="", help="可选，形如 crypto:BTC,us:AAPL")
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--limit-dates", type=int, default=10)
    ap.add_argument("--out", default=str(ROOT / "reports" / "_probe" / "samples_preview.parquet"))
    args = ap.parse_args()

    markets = [m.strip() for m in args.markets.split(",") if m.strip()]
    t0 = time.time()
    samples: list[dict] = []

    for market in markets:
        symbols = DEFAULT_SYMBOLS.get(market, [])
        frames_cache = {}
        for sym in symbols:
            frames = load_frames(market, sym)
            if len(frames) < 3:
                print(f"[skip] {market}/{sym}: 数据集不完整（先跑 build_dataset.py）")
                continue
            dates = sample_dates(frames["1d"].index, args.every, args.limit_dates)
            rows = replay_symbol(market, sym, frames, dates)
            ok = [r for r in rows if "error" not in r]
            print(f"[replay] {market}/{sym}: 采样 {len(dates)} 日 → 有方向 {len(ok)} 条")

            for r in ok:
                bars = forward_bars(frames, pd.Timestamp(r["date"]))
                res = simulate(
                    r["entry"], r["stop"], r["tp1"], r["tp2"], r["direction"], bars,
                    cost_rate=COST_RATE[market],
                )
                if res:
                    r.update(res)
                    samples.append(r)

    df = pd.DataFrame(samples)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not df.empty:
        df.to_parquet(out)

    print("\n=== 汇总 ===")
    if df.empty:
        print("无样本")
        return 0
    print(f"样本数={len(df)}  耗时={round(time.time() - t0, 1)}s")
    print(df.groupby(["market", "pool"]).size().to_string())
    print("\n按等级的平均 R：")
    print(df.groupby("grade")["r_multiple"].agg(["count", "mean"]).round(3).to_string())
    print("\n跳空穿损比例：", round(float(df["gap_beyond_stop"].mean()) * 100, 1), "%")
    print(f"输出: {out}")

    by_grade = df.groupby("grade")["r_multiple"].agg(["count", "mean"])
    summary = {
        "rows": int(len(df)),
        "elapsed_sec": round(time.time() - t0, 1),
        "by_market_pool": {
            f"{m}/{p}": int(n) for (m, p), n in df.groupby(["market", "pool"]).size().items()
        },
        "by_grade": {
            str(g): {"count": int(row["count"]), "mean_r": round(float(row["mean"]), 3)}
            for g, row in by_grade.iterrows()
        },
        "gap_beyond_stop_pct": round(float(df["gap_beyond_stop"].mean()) * 100, 1),
    }
    (out.parent / "samples_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
