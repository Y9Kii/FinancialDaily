"""News module -- market news aggregation and translation."""
from .models import NewsItem
from .fetcher import fetch_raw_news, fetch_cryptopanic_news
from .ai_pipeline import classify_items, translate_items, classify_and_translate
from .ranker import rank_news


def fetch_all_news(top_n: int = 10) -> list[NewsItem]:
    """Full pipeline: fetch -> classify -> rank -> translate top N.

    Returns up to `top_n` NewsItem objects with Chinese titles and summaries,
    keyword-classified categories and sentiment.
    Falls back to keyword matching if ZHIPU_API_KEY not set.
    """
    # Step 1: Fetch from all RSS sources
    items = fetch_raw_news()

    # Step 2: Also try CryptoPanic (optional, fails silently)
    cp_items = fetch_cryptopanic_news()
    items.extend(cp_items)

    if not items:
        return []

    # Step 3: Fast keyword classify + sentiment (no network, < 0.1s)
    items = classify_items(items)

    # Step 4: Rank by impact score, dedup, take top N
    items = rank_news(items, top_n=top_n)

    # Step 5: Translate only the top N items (~1s per item via Google Translate)
    items = translate_items(items)

    return items


def translate_news(items: list[NewsItem]) -> list[NewsItem]:
    """Backward-compatible translation entry point.

    Delegates to classify_and_translate which does classify + translate.
    For callers that already have classified items, this will re-classify
    (idempotent).
    """
    return classify_and_translate(items)
