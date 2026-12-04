"""批量构建回测数据集。

用法：
    python scripts/build_all.py --market all --days 730 --workers 4
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.dataset import build_symbol, quality_report, save_symbol  # noqa: E402
from backend.backtest.universe import universe  # noqa: E402


def build_one(market: str, sym: str, days: int, force: bool = False) -> tuple[str, dict]:
    from backend.backtest.dataset import DATA_DIR

    target = DATA_DIR / market / sym
    if not force and all((target / f"{tf}.parquet").exists() for tf in ("1d", "4h", "1h")):
        return sym, {"skipped": True}  # 断点续跑
    try:
        frames = build_symbol(market, sym, days)
        if not frames:
            return sym, {"error": "no data"}
        save_symbol(market, sym, frames)
        return sym, quality_report(frames)
    except Exception as e:
        return sym, {"error": f"{type(e).__name__}: {str(e)[:80]}"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", default="all", choices=["all", "crypto", "us", "cn"])
    ap.add_argument("--days", type=int, default=730)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true", help="忽略已有数据，强制重建")
    args = ap.parse_args()

    markets = ["crypto", "us", "cn"] if args.market == "all" else [args.market]

    for market in markets:
        syms = universe(market)
        print(f"\n=== {market}: {len(syms)} 个标的 ===", flush=True)
        t0 = time.time()
        ok = fail = 0

        if market == "cn":
            # BaoStock 登录是全局状态，不能多线程
            for sym in syms:
                name, q = build_one(market, sym, args.days, args.force)
                if "error" in q:
                    fail += 1
                    print(f"  [fail] {name}: {q['error']}", flush=True)
                else:
                    ok += 1
        else:
            with ThreadPoolExecutor(max_workers=args.workers) as ex:
                futures = {ex.submit(build_one, market, s, args.days, args.force): s for s in syms}
                for i, fut in enumerate(as_completed(futures), 1):
                    name, q = fut.result()
                    if "error" in q:
                        fail += 1
                    else:
                        ok += 1
                    if i % 10 == 0 or i == len(syms):
                        print(f"  {i}/{len(syms)} ok={ok} fail={fail}", flush=True)

        print(f"[{market}] ok={ok} fail={fail} 耗时={round(time.time() - t0, 0)}s", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
