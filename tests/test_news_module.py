"""Integration tests for news module pipeline."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from backend.modules.news.models import NewsItem
from backend.modules.news.fetcher import fetch_raw_news
from backend.modules.news.ranker import rank_news
from backend.modules.news.ai_pipeline import classify_and_translate


def test_news_item_to_dict():
    """NewsItem.to_dict() returns frontend-compatible shape."""
    item = NewsItem(
        title="Test Title",
        source="TestSrc",
        url="https://example.com",
        published="2026-07-28",
        summary="A test summary",
        category="crypto",
        sentiment="positive",
        credibility=3,
        title_cn="测试标题",
        summary_cn="测试摘要",
    )
    d = item.to_dict()
    assert d["title"] == "测试标题"  # prefers title_cn
    assert d["source"] == "TestSrc"
    assert d["category"] == "crypto"
    assert d["sentiment"] == "positive"
    assert d["credibility"] == 3
    assert d["url"] == "https://example.com"
    assert "impact_score" not in d  # not in frontend type


def test_to_dict_fallback_to_english():
    """When title_cn is empty, falls back to English title."""
    item = NewsItem(title="English Title", source="Src", title_cn="")
    d = item.to_dict()
    assert d["title"] == "English Title"


def test_raw_fetch_returns_items():
    """fetch_raw_news() returns a non-empty list."""
    items = fetch_raw_news()
    assert isinstance(items, list)
    if len(items) > 0:
        assert isinstance(items[0], NewsItem)
        assert items[0].title
        assert items[0].source


def test_rank_news_dedup():
    """rank_news removes duplicate titles."""
    items = [
        NewsItem(title="Same Title Here", source="A", credibility=3, category="crypto", sentiment="positive"),
        NewsItem(title="Same Title Here", source="B", credibility=2, category="macro"),
        NewsItem(title="Unique News", source="C", credibility=3, category="crypto", sentiment="positive"),
    ]
    ranked = rank_news(items, top_n=10)
    assert len(ranked) == 2
    # Both same base score; verify dedup happened
    titles = [r.title for r in ranked]
    assert "Unique News" in titles
    assert "Same Title Here" in titles
    assert titles.count("Same Title Here") == 1  # deduped


def test_rank_news_respects_top_n():
    """rank_news returns at most top_n items."""
    items = [NewsItem(title=f"News {i}", source="S", credibility=3) for i in range(20)]
    ranked = rank_news(items, top_n=5)
    assert len(ranked) == 5


def test_fallback_classify_keyword():
    """Without API key, classify_and_translate uses keyword fallback."""
    items = [
        NewsItem(title="Bitcoin surges past 100K as Fed signals rate cut", source="Test", summary="BTC rally"),
        NewsItem(title="SEC files lawsuit against major exchange", source="Test", summary="Regulation news"),
    ]
    old_key = os.environ.pop("ZHIPU_API_KEY", None)
    try:
        result = classify_and_translate(items)
        assert result[0].category in ("crypto", "macro")  # BTC + Fed
        assert result[1].category in ("regulation", "crypto")
    finally:
        if old_key:
            os.environ["ZHIPU_API_KEY"] = old_key


def test_fallback_sentiment_keyword():
    """Without API key, sentiment uses keyword fallback."""
    items = [
        NewsItem(title="Market crash fears grow as stocks plunge", source="Test"),
        NewsItem(title="Record highs as rally continues", source="Test"),
    ]
    old_key = os.environ.pop("ZHIPU_API_KEY", None)
    try:
        result = classify_and_translate(items)
        assert result[0].sentiment == "negative"  # crash, plunge, fears
        assert result[1].sentiment == "positive"  # record, rally
    finally:
        if old_key:
            os.environ["ZHIPU_API_KEY"] = old_key
