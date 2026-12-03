"""E2E: 报告读写闭环。

注意：必须写入临时目录，绝不能写真实的 reports/ 归档（旧版本会覆盖 2026-07-25 的真实日报）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.cache.store import save_report, load_report  # noqa: E402

TEST_DATE = "2099-01-01"

MOCK = {
    "date": TEST_DATE,
    "meta": {"generated_at": "2099-01-01T08:00:00", "symbols_analyzed": 10, "picks_count": 1},
    "market_snapshot": {"btc_price": 87000, "btc_change_24h": 2.1, "eth_price": 3400, "eth_change_24h": -1.2, "fear_greed_index": 45},
    "news": [{"title": "Test news", "source": "Test", "category": "crypto", "sentiment": "positive", "published": "2099-01-01", "url": "", "summary": "test"}],
    "picks": [{
        "rank": 1, "symbol": "BTC", "asset_type": "crypto", "price": 87000, "change_24h": 2.1,
        "score": 88.0, "direction": "long",
        "rsi": {"1h": 24.0, "4h": 28.0, "1d": 35.0},
        "ema_alignment": {"4h": "bullish", "1d": "bullish"},
        "atr_pct": 2.5, "has_divergence": "bullish", "signals": ["RSI oversold"], "warnings": [],
    }],
    "supplementary": ["test"],
}


def test_report_roundtrip(tmp_path):
    path = save_report(TEST_DATE, MOCK, output_dir=str(tmp_path))
    assert Path(path).exists(), "报告未落盘"

    loaded = load_report(TEST_DATE, output_dir=str(tmp_path))
    assert loaded is not None, "报告读取失败"
    assert loaded["picks"][0]["symbol"] == "BTC"
    assert loaded["market_snapshot"]["btc_price"] == 87000
    assert loaded["date"] == TEST_DATE

    # 不存在的日期必须返回 None
    assert load_report("2099-01-02", output_dir=str(tmp_path)) is None


def test_report_is_utf8_readable(tmp_path):
    save_report(TEST_DATE, MOCK, output_dir=str(tmp_path))
    raw = (tmp_path / TEST_DATE / "report.json").read_text(encoding="utf-8")
    assert "BTC" in raw
    json.loads(raw)  # 必须是合法 JSON
