"""AI pipeline: classify (keyword fast-path) + translate (Google / Zhipu)."""

import json
import os
from .models import NewsItem

from .sources import (
    POS_WORDS, NEG_WORDS,
    CRYPTO_KW, MACRO_KW, EARNINGS_KW, REG_KW,
)


def _keyword_classify(title: str) -> str:
    """Keyword-based category classification (fast, no network)."""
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
    """Keyword-based sentiment analysis (fast, no network)."""
    t = title.lower()
    p = sum(1 for w in POS_WORDS if w in t)
    n = sum(1 for w in NEG_WORDS if w in t)
    if p > n * 2:
        return "positive"
    if n > p * 2:
        return "negative"
    return "neutral"


def _keyword_translate(title: str, summary: str) -> tuple[str, str]:
    """Google Translate via deep_translator (per-item, network call)."""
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


def classify_items(items: list[NewsItem]) -> list[NewsItem]:
    """Fast keyword-based classify + sentiment. No network, no translation.

    Fills in item.category and item.sentiment for ranking.
    title_cn / summary_cn are left empty -- translate_items() fills those later.
    """
    for item in items:
        item.category = _keyword_classify(item.title)
        item.sentiment = _keyword_sentiment(item.title)
    return items


def translate_items(items: list[NewsItem], use_ai: bool = None) -> list[NewsItem]:
    """Translate titles and summaries to Simplified Chinese.

    If ZHIPU_API_KEY is set and use_ai is not False, uses Zhipu GLM batch translation.
    Otherwise falls back to Google Translate (one call per item).
    Only items passed in are translated -- call AFTER ranking.
    """
    if not items:
        return items

    api_key = os.environ.get("ZHIPU_API_KEY", "")
    if use_ai is False:
        api_key = ""

    if api_key:
        try:
            from zhipuai import ZhipuAI
            client = ZhipuAI(api_key=api_key)
            prompt = _build_ai_prompt(items)
            response = client.chat.completions.create(
                model="glm-4-flash",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=2048,
            )
            result_text = response.choices[0].message.content
            if "```" in result_text:
                result_text = result_text.split("```")[1]
                if result_text.startswith("json"):
                    result_text = result_text[4:]
            data = json.loads(result_text)
            results = {r["index"]: r for r in data.get("results", [])}

            for i, item in enumerate(items):
                r = results.get(i, {})
                # AI results may also override category/sentiment with better accuracy
                item.category = r.get("category", item.category)
                item.sentiment = r.get("sentiment", item.sentiment)
                item.title_cn = r.get("title_cn", "") or item.title
                item.summary_cn = r.get("summary_cn", "") or item.summary[:120]
            return items
        except Exception:
            pass  # Fall through to Google Translate

    # Google Translate fallback (per-item)
    for item in items:
        item.title_cn, item.summary_cn = _keyword_translate(item.title, item.summary)
    return items


def classify_and_translate(items: list[NewsItem]) -> list[NewsItem]:
    """Backward-compatible: classify + translate all items at once.

    Kept for existing callers. New callers should use classify_items() then
    rank_news() then translate_items() for better performance.
    """
    if not items:
        return items

    api_key = os.environ.get("ZHIPU_API_KEY", "")
    if not api_key:
        classify_items(items)
        return translate_items(items, use_ai=False)

    try:
        from zhipuai import ZhipuAI
        client = ZhipuAI(api_key=api_key)
        prompt = _build_ai_prompt(items)
        response = client.chat.completions.create(
            model="glm-4-flash",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2048,
        )
        result_text = response.choices[0].message.content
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
        classify_items(items)
        translate_items(items, use_ai=False)

    return items
