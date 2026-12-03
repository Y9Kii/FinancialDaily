"""P1-0 数据可行性探针。

目的：在写回测引擎之前，先测清楚三个数据源到底能拿多久的历史。
不修改任何现有数据，只读网络 + 输出结论。

用法:
    python scripts/probe_data.py
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "_probe"
OUT.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0"}


def _get(url: str, timeout: int = 15) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _ts(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------- OKX

def probe_okx(inst: str = "BTC-USDT", bar: str = "1H", pages: int = 200) -> dict:
    """用 history-candles 向前翻页，测最早能到哪一天。"""
    base = "https://www.okx.com/api/v5/market/history-candles"
    earliest = None
    total = 0
    after = None
    for _ in range(pages):
        q = {"instId": inst, "bar": bar, "limit": "100"}
        if after:
            q["after"] = str(after)
        url = f"{base}?{urllib.parse.urlencode(q)}"
        try:
            data = _get(url)
        except Exception as e:
            return {"source": "okx", "bar": bar, "error": str(e)[:120], "bars": total}
        rows = data.get("data") or []
        if not rows:
            break
        total += len(rows)
        oldest = int(rows[-1][0])
        earliest = oldest if earliest is None else min(earliest, oldest)
        if len(rows) < 100:
            break
        after = oldest
        time.sleep(0.12)
    return {
        "source": "okx", "symbol": inst, "bar": bar, "bars": total,
        "earliest": _ts(earliest) if earliest else None,
    }


# ---------------------------------------------------------------- Bybit

def probe_bybit(symbol: str = "AAPLUSDT", interval: str = "60", pages: int = 10) -> dict:
    base = "https://api.bybit.com/v5/market/kline"
    earliest = None
    total = 0
    end = None
    for _ in range(pages):
        q = {"category": "linear", "symbol": symbol, "interval": interval, "limit": "1000"}
        if end:
            q["end"] = str(end)
        url = f"{base}?{urllib.parse.urlencode(q)}"
        try:
            data = _get(url)
        except Exception as e:
            return {"source": "bybit", "interval": interval, "error": str(e)[:120], "bars": total}
        if data.get("retCode") != 0:
            return {"source": "bybit", "interval": interval, "error": data.get("retMsg", "?")[:120], "bars": total}
        rows = data.get("result", {}).get("list") or []
        if not rows:
            break
        total += len(rows)
        oldest = min(int(r[0]) for r in rows)
        earliest = oldest if earliest is None else min(earliest, oldest)
        if len(rows) < 1000:
            break
        end = oldest - 1
        time.sleep(0.12)
    return {
        "source": "bybit", "symbol": symbol, "interval": interval, "bars": total,
        "earliest": _ts(earliest) if earliest else None,
    }


# ---------------------------------------------------------------- BaoStock

def probe_baostock() -> list[dict]:
    try:
        import baostock as bs
    except ImportError:
        return [{"source": "baostock", "error": "not installed"}]

    out = []
    lg = bs.login()
    if lg.error_code != "0":
        return [{"source": "baostock", "error": f"login failed: {lg.error_msg}"}]

    try:
        # 日线：2015 起，前复权
        rs = bs.query_history_k_data_plus(
            "sh.600000", "date,open,high,low,close,volume",
            start_date="2015-01-01", end_date="2026-12-03", frequency="d", adjustflag="2",
        )
        rows = []
        while rs.error_code == "0" and rs.next():
            rows.append(rs.get_row_data())
        out.append({
            "source": "baostock", "symbol": "sh.600000", "freq": "d",
            "bars": len(rows), "first": rows[0][0] if rows else None,
            "last": rows[-1][0] if rows else None,
        })

        # 60 分钟：2018 起
        rs2 = bs.query_history_k_data_plus(
            "sh.600000", "time,open,high,low,close,volume",
            start_date="2018-01-01", end_date="2026-12-03", frequency="60", adjustflag="2",
        )
        rows2 = []
        while rs2.error_code == "0" and rs2.next():
            rows2.append(rs2.get_row_data())
        out.append({
            "source": "baostock", "symbol": "sh.600000", "freq": "60m",
            "bars": len(rows2), "first": rows2[0][0] if rows2 else None,
            "last": rows2[-1][0] if rows2 else None,
        })
    finally:
        bs.logout()
    return out


def main() -> int:
    results = []
    print("== OKX ==")
    for bar in ("1H", "4H", "1D"):
        r = probe_okx(bar=bar)
        results.append(r)
        print(f"  {bar}: bars={r.get('bars')} earliest={r.get('earliest')} err={r.get('error','')}")

    print("== Bybit ==")
    for iv in ("60", "240", "D"):
        r = probe_bybit(interval=iv)
        results.append(r)
        print(f"  {iv}: bars={r.get('bars')} earliest={r.get('earliest')} err={r.get('error','')}")

    print("== BaoStock ==")
    for r in probe_baostock():
        results.append(r)
        print(f"  {r.get('freq')}: bars={r.get('bars')} {r.get('first')} ~ {r.get('last')} err={r.get('error','')}")

    path = OUT / "probe_2026-12-03.json"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nresult saved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
