"""回测数据集构建：把三个市场的 OHLCV 统一成 Parquet。

设计要点
--------
1. **加密（OKX）**：`history-candles` 分页，1H 可回溯 2 年以上。
2. **美股（Yahoo）**：日线带 `adjclose`；**60 分钟无复权**，用日线因子逐日缩放。
3. **A 股（BaoStock）**：日线可选前复权；**分钟线不支持复权**，同样用日线因子缩放。
4. 统一列：`open, high, low, close, volume`，索引为交易日时间（tz-naive）。
5. 落盘：`data/backtest/{market}/{symbol}/{tf}.parquet`。

用法：
    python scripts/build_dataset.py --market crypto --symbols BTC,ETH --days 730
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "backtest"

OKX_BASE = "https://www.okx.com/api/v5/market/history-candles"
YAHOO_BASE = "https://query1.finance.yahoo.com/v8/finance/chart"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

OKX_BAR = {"1h": "1H", "4h": "4H", "1d": "1D"}
YAHOO_INTERVAL = {"1d": "1d", "60m": "60m"}

COLS = ["open", "high", "low", "close", "volume"]


# ------------------------------------------------------------------ 通用

def _get_json(url: str, timeout: int = 20) -> dict:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _frame(rows: list[list], ts_ms: bool = True, fmt: str | None = None) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["ts", *COLS])
    if ts_ms:
        df["ts"] = pd.to_datetime(df["ts"].astype("int64"), unit="ms")
    else:
        df["ts"] = pd.to_datetime(df["ts"], format=fmt)
    df = df.set_index("ts").sort_index()
    for c in COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[~df.index.duplicated(keep="last")]
    return df.dropna(subset=["close"])


def resample_4h(df: pd.DataFrame) -> pd.DataFrame:
    """把 60 分钟聚合成 4 小时（按自然时间对齐）。"""
    if df is None or df.empty:
        return pd.DataFrame(columns=COLS)
    out = df.resample("4h").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    return out.dropna(subset=["close"])


# ------------------------------------------------------------------ OKX

def okx_history(inst_id: str, bar: str, start: datetime, end: datetime | None = None,
                sleep: float = 0.12, max_pages: int = 400) -> pd.DataFrame:
    """分页抓取 OKX 历史 K 线，返回升序 DataFrame。"""
    end = end or datetime.now(timezone.utc).replace(tzinfo=None)
    start_ms = int(start.replace(tzinfo=timezone.utc).timestamp() * 1000)
    after: int | None = None
    rows: list[list] = []

    for _ in range(max_pages):
        q = {"instId": inst_id, "bar": bar, "limit": "100"}
        if after is not None:
            q["after"] = str(after)
        data = _get_json(f"{OKX_BASE}?{urllib.parse.urlencode(q)}")
        batch = data.get("data") or []
        if not batch:
            break
        rows.extend(batch)
        oldest = int(batch[-1][0])
        if oldest <= start_ms or len(batch) < 100:
            break
        after = oldest
        time.sleep(sleep)

    if not rows:
        return pd.DataFrame(columns=COLS)

    df = _frame([[r[0], r[1], r[2], r[3], r[4], r[5]] for r in rows])
    return df[df.index >= pd.Timestamp(start)]


# ------------------------------------------------------------------ Yahoo

def yahoo_daily(symbol: str, days: int) -> pd.DataFrame:
    """日线，返回前复权后的 OHLC。"""
    rng = f"{max(days, 5)}d"
    url = f"{YAHOO_BASE}/{symbol}?interval=1d&range={rng}&includeAdjustedClose=true"
    data = _get_json(url)
    res = data["chart"]["result"][0]
    ts = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q.get("close")

    rows = []
    for i, t in enumerate(ts):
        rows.append([t * 1000, q["open"][i], q["high"][i], q["low"][i], q["close"][i],
                     q.get("volume", [None] * len(ts))[i] if q.get("volume") else None,
                     adj[i]])
    df = pd.DataFrame(rows, columns=["ts", *COLS, "adjclose"])
    df["ts"] = pd.to_datetime(df["ts"], unit="ms")
    df = df.set_index("ts").sort_index().dropna(subset=["close"])
    # 统一归一到零点，否则按日对齐会错位一天
    df.index = df.index.normalize()
    df["factor"] = df["adjclose"] / df["close"]
    for c in ("open", "high", "low", "close"):
        df[c] = df[c] * df["factor"]
    return df[COLS]


def yahoo_intraday(symbol: str, daily_adj: pd.DataFrame, days: int) -> pd.DataFrame:
    """60 分钟（原始价），用日线复权因子逐日缩放。"""
    rng = f"{min(max(days, 5), 730)}d"
    url = f"{YAHOO_BASE}/{symbol}?interval=60m&range={rng}"
    data = _get_json(url)
    res = data["chart"]["result"][0]
    ts = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]

    rows = []
    for i, t in enumerate(ts):
        rows.append([t * 1000, q["open"][i], q["high"][i], q["low"][i], q["close"][i],
                     q["volume"][i] if q.get("volume") else None])
    if not rows:
        return pd.DataFrame(columns=COLS)

    df = _frame(rows)
    # Yahoo 偶尔返回整段价格为 NaN 的无效日（例如窗口首日），直接丢弃
    df = df.dropna(subset=["open", "high", "low", "close"])
    if df.empty:
        return pd.DataFrame(columns=COLS)
    # 用「当日日线复权收盘 / 当日最后一根 60m 收盘」作为缩放因子：
    # 既保留日内形态，又消除拆股造成的假跳空。
    day = df.index.normalize()
    uniq = pd.Index(day.unique()).sort_values()
    daily_close = daily_adj["close"].reindex(uniq, method="ffill")
    last_close = df["close"].groupby(day).transform("last")
    ratio = pd.Series(daily_close.reindex(day).to_numpy(), index=df.index) / last_close
    for c in ("open", "high", "low", "close"):
        df[c] = df[c] * ratio
    return df[COLS]


# ------------------------------------------------------------------ BaoStock

class BaoStockSession:
    """BaoStock 登录会话（login/logout 只做一次）。"""

    def __init__(self) -> None:
        import baostock as bs
        self.bs = bs
        self._ok = False

    def __enter__(self):
        import socket

        socket.setdefaulttimeout(20)  # BaoStock 无超时参数，靠全局 socket 超时兜底
        r = self.bs.login()
        self._ok = r.error_code == "0"
        return self

    def __exit__(self, *exc):
        if self._ok:
            self.bs.logout()
        return False

    def history(self, code: str, freq: str, start: str, end: str,
                adjustflag: str = "2") -> pd.DataFrame:
        if freq == "d":
            fields, tcol = "date,open,high,low,close,volume", "date"
        else:
            fields, tcol = "time,open,high,low,close,volume", "time"

        rs = self.bs.query_history_k_data_plus(
            code, fields, start_date=start, end_date=end,
            frequency=freq, adjustflag=adjustflag,
        )
        rows = []
        while rs.error_code == "0" and rs.next():
            rows.append(rs.get_row_data())
        if not rows:
            return pd.DataFrame(columns=COLS)
        if freq != "d":
            # BaoStock 分钟线时间形如 20200102103000000，取前 14 位解析
            rows = [[r[0][:14], *r[1:]] for r in rows]
            return _frame(rows, ts_ms=False, fmt="%Y%m%d%H%M%S")
        return _frame(rows, ts_ms=False)


def baostock_bundle(code: str, start: str, end: str) -> dict[str, pd.DataFrame]:
    """日线用前复权；60 分钟用「前复权日线 / 不复权日线」的比率缩放。"""
    with BaoStockSession() as s:
        d_adj = s.history(code, "d", start, end, adjustflag="2")
        d_raw = s.history(code, "d", start, end, adjustflag="3")
        m60 = s.history(code, "60", start, end, adjustflag="3")

    if d_adj.empty:
        return {}

    factor = (d_adj["close"] / d_raw["close"]).replace([float("inf"), float("-inf")], pd.NA).ffill()
    if not m60.empty:
        day = m60.index.normalize()
        uniq = pd.Index(day.unique()).sort_values()
        ratio = factor.reindex(uniq, method="ffill").reindex(day).to_numpy()
        for c in ("open", "high", "low", "close"):
            m60[c] = m60[c].to_numpy() * ratio

    out = {"1d": d_adj}
    if not m60.empty:
        out["1h"] = m60
        out["4h"] = resample_4h(m60)
    return out


# ------------------------------------------------------------------ 构建

def build_symbol(market: str, symbol: str, days: int) -> dict[str, pd.DataFrame]:
    end = datetime.now(timezone.utc).replace(tzinfo=None)
    start = end - timedelta(days=days)
    out: dict[str, pd.DataFrame] = {}

    if market == "crypto":
        inst = f"{symbol}-USDT"
        for tf, bar in OKX_BAR.items():
            out[tf] = okx_history(inst, bar, start, end)

    elif market == "us":
        d = yahoo_daily(symbol, days)
        out["1d"] = d
        m60 = yahoo_intraday(symbol, d, days)
        if not m60.empty:
            out["1h"] = m60
            out["4h"] = resample_4h(m60)

    elif market == "cn":
        out = baostock_bundle(symbol, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))

    else:
        raise ValueError(f"unknown market: {market}")

    return out


def save_symbol(market: str, symbol: str, frames: dict[str, pd.DataFrame]) -> Path:
    d = DATA_DIR / market / symbol
    d.mkdir(parents=True, exist_ok=True)
    for tf, df in frames.items():
        if df is not None and not df.empty:
            df.to_parquet(d / f"{tf}.parquet")
    return d


def quality_report(frames: dict[str, pd.DataFrame]) -> dict:
    rep = {}
    for tf, df in frames.items():
        if df is None or df.empty:
            rep[tf] = {"bars": 0}
            continue
        ret = df["close"].pct_change().abs()
        rep[tf] = {
            "bars": int(len(df)),
            "first": str(df.index[0])[:19],
            "last": str(df.index[-1])[:19],
            "nan": int(df[COLS].isna().sum().sum()),
            "dup": int(df.index.duplicated().sum()),
            "max_abs_ret": round(float(ret.max()), 4),
            "extreme_bars": int((ret > 0.35).sum()),
        }
    return rep


if __name__ == "__main__":
    for m, sym in (("crypto", "BTC"), ("us", "AAPL"), ("cn", "sh.600000")):
        frames = build_symbol(m, sym, 730)
        print(m, sym, quality_report(frames))
