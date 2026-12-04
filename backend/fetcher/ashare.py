"""A 股生产数据抓取（BaoStock）。

与回测的区别：
- 回测要长历史，这里只要最近约 1 年
- 回测可以慢慢跑，这里每天要跑，所以登录一次、串行抓取、带本地缓存
- 只保留最近约 400 个交易日，控制内存与耗时
"""
from __future__ import annotations

import pickle
import socket
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "cache" / "ashare"
CACHE_TTL_HOURS = 8.0
COLS = ["open", "high", "low", "close", "volume"]


def _frame(rows: list[list], fmt: str | None = None) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["ts", *COLS])
    df["ts"] = pd.to_datetime(df["ts"], format=fmt)
    df = df.set_index("ts").sort_index()
    for c in COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[~df.index.duplicated(keep="last")]
    return df.dropna(subset=["close"])


def _resample_4h(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=COLS)
    out = df.resample("4h").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    return out.dropna(subset=["close"])


def _query(bs, code: str, freq: str, start: str, end: str, adjust: str) -> pd.DataFrame:
    fields = "date,open,high,low,close,volume" if freq == "d" else "time,open,high,low,close,volume"
    rs = bs.query_history_k_data_plus(
        code, fields, start_date=start, end_date=end, frequency=freq, adjustflag=adjust,
    )
    rows = []
    while rs.error_code == "0" and rs.next():
        rows.append(rs.get_row_data())
    if not rows:
        return pd.DataFrame(columns=COLS)
    if freq != "d":
        rows = [[r[0][:14], *r[1:]] for r in rows]
        return _frame(rows, fmt="%Y%m%d%H%M%S")
    return _frame(rows)


def fetch_symbol(bs, code: str, days: int = 400) -> dict[str, pd.DataFrame]:
    end = datetime.now().strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=int(days * 1.5))).strftime("%Y-%m-%d")

    d_adj = _query(bs, code, "d", start, end, "2")
    d_raw = _query(bs, code, "d", start, end, "3")
    m60 = _query(bs, code, "60", start, end, "3")
    if d_adj.empty:
        return {}

    if not m60.empty and not d_raw.empty:
        factor = (d_adj["close"] / d_raw["close"]).replace(
            [float("inf"), float("-inf")], pd.NA
        ).ffill()
        day = m60.index.normalize()
        uniq = pd.Index(day.unique()).sort_values()
        ratio = factor.reindex(uniq, method="ffill").reindex(day).to_numpy()
        for c in ("open", "high", "low", "close"):
            m60[c] = m60[c].to_numpy() * ratio

    out = {"1d": d_adj.tail(days)}
    if not m60.empty:
        out["1h"] = m60.tail(days * 4)
        out["4h"] = _resample_4h(m60).tail(days)
    return out


def _cache_path(code: str) -> Path:
    return CACHE_DIR / f"{code.replace('.', '_')}.pkl"


def _load_cache(code: str) -> dict | None:
    p = _cache_path(code)
    if not p.exists():
        return None
    try:
        with open(p, "rb") as f:
            payload = pickle.load(f)
        age_h = (pd.Timestamp.now() - payload["t"]).total_seconds() / 3600
        if age_h > CACHE_TTL_HOURS:
            return None
        return payload["data"]
    except Exception:
        return None


def _save_cache(code: str, data: dict) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with open(_cache_path(code), "wb") as f:
            pickle.dump({"t": pd.Timestamp.now(), "data": data}, f)
    except Exception:
        pass


def fetch_all(symbols: list[str], days: int = 400, use_cache: bool = True) -> dict[str, dict]:
    """抓取一批 A 股，返回 {code: {"1d","4h","1h"}}。"""
    import baostock as bs

    socket.setdefaulttimeout(20)
    lg = bs.login()
    if lg.error_code != "0":
        print(f"  [ashare] login failed: {lg.error_msg}")
        return {}

    out: dict[str, dict] = {}
    t0 = time.time()
    try:
        for i, code in enumerate(symbols, 1):
            if use_cache:
                cached = _load_cache(code)
                if cached:
                    out[code] = cached
                    continue
            try:
                data = fetch_symbol(bs, code, days)
                if data:
                    out[code] = data
                    _save_cache(code, data)
            except Exception as e:
                print(f"  [ashare] {code} failed: {type(e).__name__}")
            if i % 10 == 0:
                print(f"  [ashare] {i}/{len(symbols)}  {time.time()-t0:.0f}s", flush=True)
    finally:
        bs.logout()
    return out
