"""回测标的池：三个市场各取一批有代表性的标的。

- 加密：项目现有的 29 个 USDT 交易对
- 美股：项目现有的 49 只美股永续
- A 股：沪深300 / 中证500 / 全市场小盘 各取 N 只（剔除 ST、退市）
"""
from __future__ import annotations

from backend.fetcher.bybit_stocks import STOCK_SWAP_MAP
from backend.fetcher.sources.symbols import DEFAULT_CRYPTO_SYMBOLS


def crypto_symbols() -> list[str]:
    return list(DEFAULT_CRYPTO_SYMBOLS)


def us_symbols() -> list[str]:
    return list(STOCK_SWAP_MAP.keys())


def _codes(rs) -> list[str]:
    # 不同接口的列顺序不同（hs300 是 updateDate,code,code_name），按字段名取
    try:
        idx = rs.fields.index("code")
    except Exception:
        idx = 0
    out = []
    while rs.error_code == "0" and rs.next():
        row = rs.get_row_data()
        if len(row) > idx and row[idx]:
            out.append(row[idx])
    return out


def _even(lst: list[str], n: int) -> list[str]:
    if len(lst) <= n:
        return lst
    step = max(1, len(lst) // n)
    return lst[::step][:n]


def cn_symbols(n_hs300: int = 40, n_zz500: int = 40, n_small: int = 40) -> list[str]:
    """用 BaoStock 拉指数成分，按等距抽样。结果缓存到 JSON，避免重复登录。"""
    import json
    import socket
    from pathlib import Path

    cache = Path(__file__).resolve().parents[2] / "data" / "backtest" / "_universe_cn.json"
    if cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if isinstance(data, list) and len(data) >= 60:
                return data
        except Exception:
            pass

    import baostock as bs

    socket.setdefaulttimeout(20)
    lg = bs.login()
    if lg.error_code != "0":
        return []
    try:
        hs300 = _codes(bs.query_hs300_stocks())
        zz500 = _codes(bs.query_zz500_stocks())
        # 全市场：优先取中小盘（sz.00 / sz.30 / sh.68），剔除 ST 与指数
        # query_all_stock 需要一个具体交易日，往前找最近有数据的一天
        from datetime import date, timedelta

        all_codes: list[str] = []
        for back in range(1, 8):
            day = (date.today() - timedelta(days=back)).strftime("%Y-%m-%d")
            all_codes = _codes(bs.query_all_stock(day=day))
            if all_codes:
                break
        excluded = set(hs300) | set(zz500)
        small = [
            c for c in all_codes
            if c not in excluded
            and (c.startswith("sh.60") or c.startswith("sh.68")
                 or c.startswith("sz.00") or c.startswith("sz.30"))
        ]
        picked = _even(hs300, n_hs300) + _even(zz500, n_zz500) + _even(small, n_small)
        # 去重保序
        seen, out = set(), []
        for c in picked:
            if c not in seen:
                seen.add(c)
                out.append(c)
        if len(out) >= 60:
            try:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
        return out
    finally:
        bs.logout()


def universe(market: str) -> list[str]:
    if market == "crypto":
        return crypto_symbols()
    if market == "us":
        return us_symbols()
    if market == "cn":
        return cn_symbols()
    raise ValueError(market)
