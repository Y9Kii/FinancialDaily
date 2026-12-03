"""构建回测数据集。

用法：
    python scripts/build_dataset.py --market cn --symbols sh.600000,sz.000001 --days 730
    python scripts/build_dataset.py --market us --symbols AAPL,NVDA --days 730
    python scripts/build_dataset.py --market crypto --symbols BTC,ETH --days 730
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.dataset import DATA_DIR, build_symbol, quality_report, save_symbol  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", required=True, choices=["crypto", "us", "cn"])
    ap.add_argument("--symbols", required=True, help="逗号分隔")
    ap.add_argument("--days", type=int, default=730)
    ap.add_argument("--report", default=str(ROOT / "reports" / "_probe" / "dataset_report.json"))
    args = ap.parse_args()

    symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    report: dict = {"market": args.market, "days": args.days, "symbols": {}}
    t0 = time.time()

    for sym in symbols:
        try:
            frames = build_symbol(args.market, sym, args.days)
            if not frames:
                print(f"[skip] {sym}: 无数据")
                continue
            path = save_symbol(args.market, sym, frames)
            q = quality_report(frames)
            report["symbols"][sym] = {"path": str(path), "quality": q}
            summary = " ".join(f"{tf}={v.get('bars', 0)}" for tf, v in q.items())
            print(f"[ok] {sym}: {summary}")
        except Exception as e:
            report["symbols"][sym] = {"error": f"{type(e).__name__}: {e}"}
            print(f"[fail] {sym}: {type(e).__name__}: {e}")

    report["elapsed_sec"] = round(time.time() - t0, 1)
    out = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n数据集目录: {DATA_DIR}")
    print(f"报告: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
