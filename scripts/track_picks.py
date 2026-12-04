"""实盘跟踪：把历史日报里的推荐，用之后的价格算实际结果。

用法：
    python scripts/track_picks.py --min-age-days 10
    python scripts/track_picks.py --summary

说明：
- 只读 reports/ 与 data/backtest/，不改任何生产数据
- 结果追加写入 reports/_probe/tracked.jsonl（按 日期+标的 去重）
- 推荐出现不足 min-age-days 天的，暂时跳过
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.backtest.forward import simulate  # noqa: E402

REPORTS = ROOT / "reports"
DATA = ROOT / "data" / "backtest"
OUT = REPORTS / "_probe" / "tracked.jsonl"
COST = {"crypto": 0.002, "us": 0.001, "cn": 0.001}
HORIZON_DAYS = 60


def load_bars(market: str, symbol: str) -> pd.DataFrame | None:
    base = DATA / market / symbol
    for tf in ("1h", "1d"):
        p = base / f"{tf}.parquet"
        if p.exists():
            try:
                return pd.read_parquet(p)
            except Exception:
                continue
    return None


def find_fill(bars: pd.DataFrame, entry: float, direction: str):
    """找第一根「触及挂单价」的 K 线；返回 (位置, 时间, 成交价)。"""
    for i, (ts, row) in enumerate(bars.iterrows()):
        o, h, l = float(row["open"]), float(row["high"]), float(row["low"])
        if direction == "long" and l <= entry:
            return i, ts, (o if o < entry else entry)
        if direction == "short" and h >= entry:
            return i, ts, (o if o > entry else entry)
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-age-days", type=int, default=10)
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()

    today = datetime.now().date()
    seen = set()
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                seen.add((r["date"], r["symbol"]))
            except Exception:
                continue

    new_rows = []
    pending = 0
    for rp in sorted(REPORTS.glob("*/report.json")):
        date_str = rp.parent.name
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        age = (today - d).days
        if age < args.min_age_days:
            pending += 1
            continue
        data = json.loads(rp.read_text(encoding="utf-8"))
        for p in data.get("picks", []):
            key = (date_str, p["symbol"])
            if key in seen:
                continue
            tl = p.get("trade_levels") or {}
            if not tl or p.get("direction") not in ("long", "short"):
                continue
            market = p.get("market") or ("us" if p.get("asset_type") == "stock" else "crypto")
            bars = load_bars(market, p["symbol"])
            if bars is None or bars.empty:
                continue
            start = pd.Timestamp(d) + pd.Timedelta(days=1)
            end = pd.Timestamp(d) + pd.Timedelta(days=HORIZON_DAYS)
            seg = bars[(bars.index > start) & (bars.index <= end)]
            if seg.empty:
                continue
            fill = find_fill(seg, float(tl["entry_price"]), p["direction"])
            if fill is None:
                continue  # 挂单未触发，不算一笔交易
            i, fill_ts, fill_price = fill
            risk_pct = abs(fill_price - float(tl["stop_loss"])) / max(fill_price, 1e-9)
            if risk_pct < 0.002 or risk_pct > 0.2:
                continue  # 止损过近（R 会爆炸）或过远（计划异常），跳过
            seg2 = seg.iloc[i:]
            res = simulate(fill_price, float(tl["stop_loss"]),
                           float(tl.get("partial_tp1") or 0),
                           float(tl.get("partial_tp2") or 0),
                           p["direction"], seg2, cost_rate=COST.get(market, 0.002))
            if not res:
                continue
            new_rows.append({
                "date": date_str, "symbol": p["symbol"], "market": market,
                "grade": (p.get("trade_type") or {}).get("risk_grade", ""),
                "direction": p["direction"], "score": p.get("score"),
                "fill_price": round(fill_price, 4), "fill_time": str(fill_ts),
                **res,
            })

    if new_rows:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT, "a", encoding="utf-8") as f:
            for r in new_rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"新增 {len(new_rows)} 条跟踪记录 → {OUT}")
    else:
        print(f"没有新的可评估记录（{pending} 份日报未满 {args.min_age_days} 天）")

    if args.summary or OUT.exists():
        rows = []
        if OUT.exists():
            for line in OUT.read_text(encoding="utf-8").splitlines():
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
        if not rows:
            print("暂无累计记录")
            return 0
        df = pd.DataFrame(rows)
        print(f"\n累计 {len(df)} 条")
        g = df.groupby(["market", "grade"])["r_multiple"].agg(
            n="count", mean="mean", win=lambda s: float((s > 0).mean() * 100))
        print(g.round(3).to_string())
        print(f"\n整体：均 R {df['r_multiple'].mean():+.3f}，"
              f"胜率 {(df['r_multiple'] > 0).mean()*100:.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
