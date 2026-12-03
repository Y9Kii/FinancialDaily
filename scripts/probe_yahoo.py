"""Yahoo Finance 可行性探针：确认日线与 60 分钟能取多长。"""
import datetime
import json
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def probe(symbol: str, interval: str, rng: str) -> dict:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        f"?interval={interval}&range={rng}&includeAdjustedClose=true"
    )
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
        res = data["chart"]["result"][0]
        ts = res.get("timestamp") or []
        adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
        quote = res["indicators"]["quote"][0]
        closes = [c for c in quote.get("close", []) if c is not None]
        first = datetime.datetime.fromtimestamp(ts[0]).strftime("%Y-%m-%d") if ts else None
        last = datetime.datetime.fromtimestamp(ts[-1]).strftime("%Y-%m-%d") if ts else None
        return {
            "symbol": symbol, "interval": interval, "range": rng,
            "bars": len(ts), "first": first, "last": last,
            "adjclose": bool(adj), "valid_close": len(closes),
        }
    except Exception as e:
        return {"symbol": symbol, "interval": interval, "range": rng,
                "error": f"{type(e).__name__}: {str(e)[:100]}"}


if __name__ == "__main__":
    for sym in ("AAPL", "NVDA", "TSLA"):
        for interval, rng in (("1d", "2y"), ("60m", "730d")):
            r = probe(sym, interval, rng)
            print(r)
