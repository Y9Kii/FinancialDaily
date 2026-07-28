"""News module — market news aggregation and translation."""
from .models import NewsItem
from .fetcher import fetch_raw_news, fetch_cryptopanic_news
from .ai_pipeline import classify_and_translate
from .ranker import rank_news


def fetch_all_news(top_n: int = 10) -> list[NewsItem]:
    """Full pipeline: fetch all sources → AI classify/translate → rank → top N.

    Returns up to `top_n` NewsItem objects with Chinese titles and summaries,
    AI-classified categories and sentiment.
    Falls back to keyword matching if ZHIPU_API_KEY not set.
    """
    # Step 1: Fetch from all RSS sources
    items = fetch_raw_news()

    # Step 2: Also try CryptoPanic (optional, fails silently)
    cp_items = fetch_cryptopanic_news()
    items.extend(cp_items)

    # Step 3: AI pipeline (classify + sentiment + translate)
    items = classify_and_translate(items)

    # Step 4: Rank and return top N
    return rank_news(items, top_n=top_n)


def translate_news(items: list[NewsItem]) -> list[NewsItem]:
    """Backward-compatible translation entry point.

    Delegates to the full AI pipeline. For callers that already have
    classified items, this will re-classify (idempotent).
    """
    return classify_and_translate(items)
