"""时点回放：按采样日截断历史，调用**生产评分函数**，产出评分卡。

关键约束
--------
- 必须截断到采样日（含当日收盘），不允许看到之后的数据
- 回放时跳过联网取资金费率（`FD_SKIP_FUNDING=1`），否则每条样本都会打一次网络
- 方向为 wait 的样本不入库（没有交易计划）
"""
from __future__ import annotations

import os

os.environ.setdefault("FD_SKIP_FUNDING", "1")

import pandas as pd  # noqa: E402

from backend.modules.opportunities.scoring import score_symbol  # noqa: E402

ASSET_TYPE = {"crypto": "crypto", "us": "stock", "cn": "stock"}
COST_RATE = {"crypto": 0.002, "us": 0.001, "cn": 0.001}


def sample_dates(index: pd.DatetimeIndex, every: int = 5, limit: int | None = None) -> list[pd.Timestamp]:
    """从交易日序列里等间隔取采样日。"""
    days = pd.Index(sorted(pd.DatetimeIndex(index).normalize().unique()))
    picked = list(days[::every])
    if limit:
        picked = picked[-limit:]
    return picked


def _cutoff(date: pd.Timestamp) -> pd.Timestamp:
    """采样日当天收盘（含当日所有周期）。"""
    return date + pd.Timedelta(hours=23, minutes=59, seconds=59)


def _slice(frames: dict[str, pd.DataFrame], date: pd.Timestamp, min_bars: int = 60):
    out = {}
    end = _cutoff(date)
    for tf in ("1d", "4h", "1h"):
        df = frames.get(tf)
        if df is None or len(df) == 0:
            return None
        sub = df[df.index <= end]
        if len(sub) < min_bars:
            return None
        out[tf] = sub
    return out


def replay_symbol(market: str, symbol: str, frames: dict[str, pd.DataFrame],
                  dates: list[pd.Timestamp]) -> list[dict]:
    rows: list[dict] = []
    for d in dates:
        ohlcv = _slice(frames, d)
        if ohlcv is None:
            continue
        price = float(ohlcv["1h"]["close"].iloc[-1])
        try:
            card = score_symbol(
                symbol, ASSET_TYPE[market], ohlcv,
                {symbol: {"price": price, "change_24h": 0}}, 0, 50,
            )
        except Exception as e:  # 单条失败不影响整体
            rows.append({"market": market, "symbol": symbol, "date": str(d.date()),
                         "error": f"{type(e).__name__}: {str(e)[:60]}"})
            continue

        if card is None or card.direction == "wait" or not card.trade_levels:
            continue
        tl = card.trade_levels
        if tl.entry_price <= 0 or tl.stop_loss <= 0 or not tl.partial_tp1:
            continue

        rows.append({
            "market": market,
            "symbol": symbol,
            "date": str(d.date()),
            "pool": getattr(card, "market_type", "trend"),
            "direction": card.direction,
            "score": round(float(card.total), 2),
            "grade": card.trade_type.risk_grade if card.trade_type else "",
            "entry": float(tl.entry_price),
            "stop": float(tl.stop_loss),
            "tp1": float(tl.partial_tp1),
            "tp2": float(tl.partial_tp2 or 0),
            "rr_tp2": float(tl.rr_tp2 or 0),
            "atr_pct": round(float(getattr(card, "atr_pct", 0) or 0), 2),
        })
    return rows


def forward_bars(frames: dict[str, pd.DataFrame], date: pd.Timestamp,
                 horizon_days: int = 14) -> pd.DataFrame:
    """取采样日**收盘之后**的 1H 行情用于撮合。"""
    df = frames.get("1h")
    if df is None:
        return pd.DataFrame()
    start = _cutoff(date)
    end = start + pd.Timedelta(days=horizon_days)
    return df[(df.index > start) & (df.index <= end)]
