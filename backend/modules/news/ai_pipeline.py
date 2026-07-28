"""AI pipeline: Zhipu GLM for classification, sentiment, and translation."""
import json
import os
from .models import NewsItem

# Fallback imports (used when AI unavailable)
from .sources import (
    POS_WORDS, NEG_WORDS,
    CRYPTO_KW, MACRO_KW, EARNINGS_KW, REG_KW,
)


def _keyword_classify(title: str) -> str:
    """Fallback: keyword-based category classification."""
    t = title.lower()
    if any(k in t for k in REG_KW):
        return "regulation"
    if any(k in t for k in EARNINGS_KW):
        return "earnings"
    if any(k in t for k in MACRO_KW):
        return "macro"
    if any(k in t for k in CRYPTO_KW):
        return "crypto"
    return "general"


def _keyword_sentiment(title: str) -> str:
    """Fallback: keyword-based sentiment analysis."""
    t = title.lower()
    p = sum(1 for w in POS_WORDS if w in t)
    n = sum(1 for w in NEG_WORDS if w in t)
    if p > n * 2:
        return "positive"
    if n > p * 2:
        return "negative"
    return "neutral"


def _keyword_translate(title: str, summary: str) -> tuple[str, str]:
    """Fallback: Google Translate via deep_translator."""
    try:
        from deep_translator import GoogleTranslator
        t = GoogleTranslator(source="en", target="zh-CN")
        title_cn = t.translate(title)
        summary_cn = t.translate(summary[:300])[:120] if summary else title_cn
        return title_cn, summary_cn
    except Exception:
        return title, summary[:120]


def _build_ai_prompt(items: list[NewsItem]) -> str:
    """Build a batch prompt for Zhipu GLM."""
    lines = []
    for i, item in enumerate(items):
        lines.append(f"[{i}] title: {item.title}")
        if item.summary:
            lines.append(f"[{i}] summary: {item.summary[:200]}")
    joined = "\n".join(lines)
    return f"""Analyze the following financial news items. For each item, return:

- category: one of "crypto", "macro", "regulation", "earnings", "general"
- sentiment: one of "positive", "negative", "neutral"
- title_cn: Chinese translation (Simplified Chinese)
- summary_cn: Chinese summary (max 120 characters)

Respond in JSON format: {{"results": [{{"index": 0, "category": "...", "sentiment": "...", "title_cn": "...", "summary_cn": "..."}}, ...]}}

News items:
{joined}"""


def classify_and_translate(items: list[NewsItem]) -> list[NewsItem]:
    """Run AI pipeline: classify + sentiment + translate for all items.

    Falls back to keyword matching + Google Translate if:
    - ZHIPU_API_KEY not set
    - zhipuai SDK not installed
    - API call fails (rate limit, timeout, etc.)
    """
    if not items:
        return items

    api_key = os.environ.get("ZHIPU_API_KEY", "")
    if not api_key:
        # No API key -- use keyword fallback
        for item in items:
            item.category = _keyword_classify(item.title)
            item.sentiment = _keyword_sentiment(item.title)
            item.title_cn, item.summary_cn = _keyword_translate(item.title, item.summary)
        return items

    try:
        from zhipuai import ZhipuAI
        client = ZhipuAI(api_key=api_key)
        prompt = _build_ai_prompt(items)
        response = client.chat.completions.create(
            model="glm-4-flash",  # Free tier model
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2048,
        )
        result_text = response.choices[0].message.content
        # Extract JSON from response (may be wrapped in markdown)
        if "```" in result_text:
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
        data = json.loads(result_text)
        results = {r["index"]: r for r in data.get("results", [])}

        for i, item in enumerate(items):
            r = results.get(i, {})
            item.category = r.get("category", "general")
            item.sentiment = r.get("sentiment", "neutral")
            item.title_cn = r.get("title_cn", "") or item.title
            item.summary_cn = r.get("summary_cn", "") or item.summary[:120]
    except Exception:
        # API failure -- fall back to keyword matching
        for item in items:
            item.category = _keyword_classify(item.title)
            item.sentiment = _keyword_sentiment(item.title)
            item.title_cn, item.summary_cn = _keyword_translate(item.title, item.summary)

    return items
