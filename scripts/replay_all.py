"""批量回放：对 data/backtest 下所有标的生成样本。

用法：
    python scripts/replay_all.py --every 5 --workers 8
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def worker(task: tuple[str, str, int, int]) -> list[dict]:
    market, sym, every, limit = task
    from backend.backtest.dataset import DATA_DIR
    from backend.backtest.forward import simulate
    from backend.backtest.replay import COST_RATE, forward_bars, replay_symbol, sample_dates

    frames = {}
    for tf in ("1d", "4h", "1h"):
        p = DATA_DIR / market / sym / f"{tf}.parquet"
        if not p.exists():
            return []
        frames[tf] = pd.read_parquet(p)
    if len(frames) < 3:
        return []

    dates = sample_dates(frames["1d"].index, every, limit)
    rows = replay_symbol(market, sym, frames, dates)

    out = []
    for r in rows:
        if "error" in r:
            continue
        bars = forward_bars(frames, pd.Timestamp(r["date"]))
        res = simulate(r["entry"], r["stop"], r["tp1"], r["tp2"], r["direction"], bars,
                       cost_rate=COST_RATE[market])
        if res:
            r.update(res)
            out.append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--limit-dates", type=int, default=0, help="0 表示全部")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--markets", default="", help="逗号分隔，只跑指定市场；空=全部")
    ap.add_argument("--max-per-market", type=int, default=0, help="每个市场最多取多少标的（0=全部）")
    ap.add_argument("--merge-into", default="", help="把结果合并进已有 parquet（替换同市场行）")
    ap.add_argument("--out", default=str(ROOT / "reports" / "_probe" / "samples_all.parquet"))
    args = ap.parse_args()

    from backend.backtest.dataset import DATA_DIR

    want = {m.strip() for m in args.markets.split(",") if m.strip()}
    tasks = []
    for market_dir in sorted(DATA_DIR.iterdir()) if DATA_DIR.exists() else []:
        if not market_dir.is_dir():
            continue
        if want and market_dir.name not in want:
            continue
        sym_dirs = [d for d in sorted(market_dir.iterdir()) if d.is_dir()]
        if args.max_per_market:
            sym_dirs = sym_dirs[: args.max_per_market]
        for sym_dir in sym_dirs:
            tasks.append((market_dir.name, sym_dir.name, args.every, args.limit_dates))

    print(f"标的数={len(tasks)} every={args.every} workers={args.workers}", flush=True)
    t0 = time.time()
    rows: list[dict] = []
    with Pool(args.workers) as pool:
        for i, part in enumerate(pool.imap_unordered(worker, tasks, chunksize=1), 1):
            rows.extend(part)
            if i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)} 样本={len(rows)}", flush=True)

    df = pd.DataFrame(rows)
    out = Path(args.merge_into or args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.merge_into and out.exists():
        old = pd.read_parquet(out)
        keep = old[~old["market"].isin(want)] if want else old.iloc[0:0]
        df = pd.concat([keep, df], ignore_index=True)
        print(f"\n合并：保留 {len(keep)} 条旧样本 + 新增 {len(rows)} 条 → 共 {len(df)} 条")
    if not df.empty:
        df.to_parquet(out)
        print("\n=== 按市场/池 ===")
        print(df.groupby(["market", "pool"]).size().to_string())
        print("\n=== 按等级 ===")
        print(df.groupby(["market", "grade"])["r_multiple"].agg(["count", "mean"]).round(3).to_string())
        print("\n跳空穿损比例:", round(float(df["gap_beyond_stop"].mean()) * 100, 1), "%")

    summary = {
        "symbols": len(tasks),
        "samples": int(len(df)),
        "elapsed_sec": round(time.time() - t0, 1),
        "path": str(out),
    }
    (out.parent / "samples_all_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n耗时 {summary['elapsed_sec']}s → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
