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

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


LABEL_DAYS = 30      # 标签窗口
FILL_DAYS = 14       # 挂单有效期
SLIP = {"crypto": 0.001, "us": 0.0005, "cn": 0.001}  # 往返滑点


def find_fill(bars: pd.DataFrame, entry: float, direction: str):
    for i, (ts, row) in enumerate(bars.iterrows()):
        o, h, l = float(row["open"]), float(row["high"]), float(row["low"])
        if direction == "long" and l <= entry:
            return i, ts, (o if o < entry else entry)
        if direction == "short" and h >= entry:
            return i, ts, (o if o > entry else entry)
    return None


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

    dates = sample_dates(frames["1d"].index, every, limit, seed=sym)
    rows = replay_symbol(market, sym, frames, dates)

    out = []
    for r in rows:
        if "error" in r:
            continue
        bars = forward_bars(frames, pd.Timestamp(r["date"]), horizon_days=LABEL_DAYS)
        if bars.empty:
            continue
        fill = find_fill(bars, r["entry"], r["direction"])
        if fill is None:
            continue  # 挂单未触发，不生成样本
        i, fts, fprice = fill
        if (fts - pd.Timestamp(r["date"])) > pd.Timedelta(days=FILL_DAYS):
            continue
        seg = bars.iloc[i:]
        res = simulate(fprice, r["stop"], r["tp1"], r["tp2"], r["direction"], seg,
                       cost_rate=COST_RATE[market] + SLIP[market])
        if not res:
            continue
        risk = abs(fprice - r["stop"])
        if risk <= 0:
            continue
        path = seg.iloc[: res["bars_held"] + 1]
        if r["direction"] == "long":
            mfe = (float(path["high"].max()) - fprice) / risk
            mae = (fprice - float(path["low"].min())) / risk
        else:
            mfe = (fprice - float(path["low"].min())) / risk
            mae = (float(path["high"].max()) - fprice) / risk
        r.update(res)
        r.update({
            "entry_fill": round(fprice, 6),
            "fill_time": str(fts),
            "label_start": str(fts),
            "label_end": str(res.get("exit_time", "")),
            "mfe_r": round(float(mfe), 3),
            "mae_r": round(float(mae), 3),
        })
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
    out = Path(args.merge_into or args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    preserve = pd.DataFrame()
    if args.merge_into and out.exists():
        old = pd.read_parquet(out)
        preserve = old[~old["market"].isin(want)] if want else old.iloc[0:0]
        print(f"合并模式：保留 {len(preserve)} 条旧样本", flush=True)

    by_market: dict[str, list] = {}
    for t in tasks:
        by_market.setdefault(t[0], []).append(t)

    def finalize(rs: list[dict]) -> pd.DataFrame:
        d = pd.DataFrame(rs)
        if d.empty or "label_start" not in d.columns:
            return d
        d["label_start"] = pd.to_datetime(d["label_start"])
        d["label_end"] = pd.to_datetime(d["label_end"], errors="coerce").fillna(d["label_start"])
        d["uniq_w"] = 1.0
        for _, g in d.groupby(["market", "symbol"]):
            s = g["label_start"].to_numpy()
            e = g["label_end"].to_numpy()
            cnt = np.array([((s <= ei) & (e >= si)).sum() for si, ei in zip(s, e)])
            d.loc[g.index, "uniq_w"] = 1.0 / np.maximum(cnt, 1)
        d["uniq_w"] = d["uniq_w"].round(3)
        return d

    rows: list[dict] = []
    for market in sorted(by_market):
        mt = by_market[market]
        before = len(rows)
        print(f"\n--- {market}: {len(mt)} 标的 ---", flush=True)
        with Pool(args.workers) as pool:
            for i, part in enumerate(pool.imap_unordered(worker, mt, chunksize=1), 1):
                rows.extend(part)
                if i % 20 == 0 or i == len(mt):
                    print(f"  {i}/{len(mt)} 本市场新增={len(rows)-before} 累计={len(rows)}", flush=True)
        d = finalize(rows)
        if not d.empty:
            if not preserve.empty:
                d = pd.concat([preserve, d], ignore_index=True)
            d.to_parquet(out)
            print(f"  [checkpoint] {out.name}: {len(d)} 条", flush=True)

    df = finalize(rows)
    if not df.empty and not preserve.empty:
        df = pd.concat([preserve, df], ignore_index=True)
    if not df.empty:
        df.to_parquet(out)
        print("\n=== 按市场/池 ===")
        print(df.groupby(["market", "pool"]).size().to_string())
        print("\n=== 按等级 ===")
        print(df.groupby(["market", "grade"])["r_multiple"].agg(["count", "mean"]).round(3).to_string())
        print("\n跳空穿损比例:", round(float(df["gap_beyond_stop"].mean()) * 100, 1), "%")
        print(f"\n唯一性权重：均值 {df['uniq_w'].mean():.3f}  最小 {df['uniq_w'].min():.3f}")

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
