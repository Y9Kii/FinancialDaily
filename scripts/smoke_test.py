# scripts/smoke_test.py
"""不依赖网络的端到端冒烟测试：验证评分流水线仍然完整。

用法:
    python scripts/smoke_test.py

覆盖: 指标计算 -> 市场状态 -> 交易类型 -> 止损止盈 -> 18 项评分 -> 中文叙述
不覆盖: 数据抓取、新闻、前端（这些需要网络或浏览器）。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.modules.opportunities.scoring import score_symbol  # noqa: E402

EXPECTED_INDICATORS = 18


def make_ohlcv(n=420, drift=0.6, vol=0.5, seed=1):
    """构造一段确定性上涨的合成 K 线，避免依赖真实行情。"""
    rng = np.random.default_rng(seed)
    base = 100 * np.exp(np.linspace(0, drift, n))
    close = np.maximum(base + rng.normal(0, vol, n), 5.0)
    idx = pd.date_range("2025-01-01", periods=n, freq="h")
    return pd.DataFrame(
        {
            "open": close + rng.normal(0, 0.1, n),
            "high": close + rng.uniform(0.1, 0.8, n),
            "low": close - rng.uniform(0.1, 0.8, n),
            "close": close,
            "volume": rng.uniform(100, 1000, n),
        },
        index=idx,
    )


def main() -> int:
    for seed in range(1, 8):
        ohlcv = {
            "1d": make_ohlcv(420, 0.7, 0.4, seed),
            "4h": make_ohlcv(420, 0.5, 0.3, seed + 10),
            "1h": make_ohlcv(420, 0.3, 0.2, seed + 20),
        }
        prices = {"TEST": {"price": float(ohlcv["1h"]["close"].iloc[-1]), "change_24h": 1.2}}
        card = score_symbol("TEST", "crypto", ohlcv, prices, btc_change=1.0, fg=55)
        assert card is not None, "score_symbol 返回 None"

        if card.direction == "wait":
            print(f"seed={seed}: 无方向，跳过")
            continue

        levels = card.trade_levels
        assert len(card.details) == EXPECTED_INDICATORS, f"指标数应为 {EXPECTED_INDICATORS}，实际 {len(card.details)}"
        assert card.trade_type and card.trade_type.risk_grade, "缺少评级"
        assert levels and levels.entry_price > 0 and levels.stop_loss > 0 and levels.take_profit > 0, "缺少价位"
        if card.direction == "long":
            assert levels.stop_loss < levels.entry_price < levels.partial_tp1, "做多位次关系错误"
        else:
            assert levels.stop_loss > levels.entry_price > levels.partial_tp1, "做空位次关系错误"
        assert card.trade_logic and card.bear_case and card.invalidation, "缺少叙述文本"

        print(
            f"seed={seed}: dir={card.direction} total={card.total} grade={card.trade_type.risk_grade} "
            f"indicators={len(card.details)} entry={levels.entry_price} sl={levels.stop_loss} "
            f"tp1={levels.partial_tp1} rr={levels.rr_tp2} pos={card.trade_type.position_pct}% "
            f"ex={card.ex_tags}"
        )
        print("SMOKE OK")
        return 0

    raise AssertionError("所有随机种子都未产生有方向的评分卡")


if __name__ == "__main__":
    raise SystemExit(main())
