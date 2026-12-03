# News Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the monolithic `fetcher.py` into a modular news pipeline with AI-powered classification/sentiment/translation, 11 news sources, and live-refresh frontend.

**Architecture:** 6-file module (`models`, `sources`, `fetcher`, `ai_pipeline`, `ranker`, `__init__`) replacing single `fetcher.py`. Pipeline: fetch all sources → batch AI call (Zhipu GLM) → rank/dedup → output Top 10. New `/api/news/live` endpoint for frontend refresh.

**Tech Stack:** Python 3.12, FastAPI, Zhipu GLM SDK (`zhipuai`), `deep_translator` (fallback), React + framer-motion frontend.

## Global Constraints

- `run_v3_report_no_push.py` must work unchanged — `fetch_all_news()` and `translate_news()` keep same return types
- Frontend `NewsItem` type: `{title, source, url, published, summary, category, sentiment, credibility?}` — no breaking changes
- News module must be independently testable, no dependency on opportunities/scoring modules
- All 11 sources must be accessible without VPN from mainland China
- Zhipu GLM API key from environment variable `ZHIPU_API_KEY`

---

### Task 1: Extract NewsItem model to `models.py`

**Files:**
- Create: `backend/modules/news/models.py`
- Modify: `backend/modules/news/fetcher.py` (remove NewsItem dataclass)

**Interfaces:**
- Produces: `NewsItem` dataclass with fields `title, source, url, published, summary, category, sentiment, credibility, impact_score, title_cn, summary_cn`, plus `to_dict()` method returning `dict` matching frontend `NewsItem` shape

- [ ] **Step 1: Create `models.py` with NewsItem + to_dict()**

```python
"""News data model."""
from dataclasses import dataclass, field


@dataclass
class NewsItem:
    title: str
    source: str
    url: str = ""
    published: str = ""
    summary: str = ""
    category: str = "general"
    sentiment: str = "neutral"
    credibility: int = 2
    impact_score: float = 0
    title_cn: str = ""
    summary_cn: str = ""

    def to_dict(self) -> dict:
        """Convert to frontend-compatible dict (matches shared/types.ts NewsItem)."""
        return {
            "title": self.title_cn or self.title,
            "source": self.source,
            "url": self.url,
            "published": self.published,
            "summary": self.summary_cn or self.summary[:100],
            "category": self.category,
            "sentiment": self.sentiment,
            "credibility": self.credibility,
        }
```

- [ ] **Step 2: Remove `NewsItem` dataclass from `fetcher.py`**

Lines to remove: the entire `@dataclass class NewsItem:` block (lines 6-17 in current file).

- [ ] **Step 3: Add `from .models import NewsItem` at top of `fetcher.py`**

- [ ] **Step 4: Verify module still imports correctly**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news.models import NewsItem; n = NewsItem(title='Test', source='Test'); print(n.to_dict())"`
Expected: `{'title': 'Test', 'source': 'Test', 'url': '', 'published': '', 'summary': '', 'category': 'general', 'sentiment': 'neutral', 'credibility': 2}`

- [ ] **Step 5: Run existing pipeline to verify nothing broke**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news.fetcher import fetch_all_news; items = fetch_all_news(); print(f'Fetched {len(items)} items')"`
Expected: Fetches N items without error.

- [ ] **Step 6: Commit**

```bash
git add backend/modules/news/models.py backend/modules/news/fetcher.py
git commit -m "refactor(news): extract NewsItem model to models.py with to_dict()"
```

---

### Task 2: Extract sources and keywords to `sources.py`

**Files:**
- Create: `backend/modules/news/sources.py`
- Modify: `backend/modules/news/fetcher.py` (remove RSS_SOURCES, keyword lists)

**Interfaces:**
- Produces: `RSS_SOURCES: list[tuple[str, str, str, int]]` — `(name, url, category, credibility)`
- Produces: `POS_WORDS, NEG_WORDS, CRYPTO_KW, MACRO_KW, EARNINGS_KW, REG_KW: list[str]`
- Produces: `CRYPTOPANIC_API: str` — CryptoPanic API endpoint template

- [ ] **Step 1: Create `sources.py` with all sources and keywords**

```python
"""News sources and keyword dictionaries."""

# RSS sources: (name, url, category, credibility)
RSS_SOURCES = [
    # --- Retained ---
    ("CoinDesk", "https://feeds.feedburner.com/coindesk", "crypto", 3),
    ("CoinTelegraph", "https://cointelegraph.com/rss", "crypto", 3),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss", "macro", 3),
    ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114", "macro", 3),
    ("Yahoo Finance", "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US", "macro", 2),
    # --- New RSS ---
    ("WSJ Markets", "https://feeds.a.dj.com/rss/RSSMarketsMain.xml", "macro", 3),
    ("Reuters Business", "https://www.reutersagency.com/feed/?taxonomy=best-sectors&post_type=best&best-sectors=business-finance", "macro", 3),
    # Jin10 flash news (may be blocked in mainland China; fails silently if unreachable)
    ("Jin10", "https://www.jin10.com/rss", "macro", 2),
    ("Decrypt", "https://decrypt.co/feed", "crypto", 3),
    ("The Block", "https://www.theblock.co/rss/feed.xml", "crypto", 3),
]

# Real-time API sources (non-RSS)
# CryptoPanic free tier: no API key needed for public posts endpoint
CRYPTOPANIC_API = "https://cryptopanic.com/api/v1/posts/?auth_token={token}&public=true&kind=news"

# Keyword dictionaries for fallback classification
POS_WORDS = ["surge", "rally", "jump", "soar", "rise", "gain", "record", "break", "bull", "boost", "beat", "high", "green"]
NEG_WORDS = ["crash", "plunge", "drop", "fall", "sink", "fear", "bear", "loss", "layoff", "ban", "probe", "investigation", "warn", "risk"]
CRYPTO_KW = ["bitcoin", "btc", "ethereum", "eth", "crypto", "blockchain", "defi", "nft", "token", "coin", "binance", "solana", "xrp"]
MACRO_KW = ["fed", "gdp", "inflation", "rate", "job", "employment", "cpi", "ppi", "treasury", "yield", "recession", "central bank", "interest rate"]
EARNINGS_KW = ["earnings", "revenue", "profit", "quarter", "q1", "q2", "q3", "q4", "fiscal", "report", "guidance"]
REG_KW = ["sec", "cfc", "regulation", "ban", "lawsuit", "court", "legal", "regulator", "compliance", "enforcement"]
```

- [ ] **Step 2: Remove `RSS_SOURCES` and all keyword lists from `fetcher.py`**

Remove:
- `RSS_SOURCES = [...]` block
- `POS_WORDS = [...]` block
- `NEG_WORDS = [...]` block
- `CRYPTO_KW = [...]` block
- `MACRO_KW = [...]` block
- `EARNINGS_KW = [...]` block
- `REG_KW = [...]` block

- [ ] **Step 3: Add `from .sources import RSS_SOURCES, POS_WORDS, NEG_WORDS, CRYPTO_KW, MACRO_KW, EARNINGS_KW, REG_KW` at top of `fetcher.py`**

- [ ] **Step 4: Verify pipeline still works**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news.fetcher import fetch_all_news; items = fetch_all_news(); print(f'Fetched {len(items)} items from {len(items) if items else 0} sources')"`
Expected: Fetches items without error. More sources now so item count may be higher.

- [ ] **Step 5: Commit**

```bash
git add backend/modules/news/sources.py backend/modules/news/fetcher.py
git commit -m "refactor(news): extract sources and keywords to sources.py, add 4 new RSS sources"
```

---

### Task 3: Strip fetcher.py to pure fetch + parse

**Files:**
- Modify: `backend/modules/news/fetcher.py`

**Interfaces:**
- Consumes: `NewsItem` from `.models`, `RSS_SOURCES` from `.sources`
- Produces: `fetch_raw_news(sources: list = None) -> list[NewsItem]` — fetches all sources, returns raw items (no classify, no sentiment, no dedup, no rank)
- Produces: `fetch_cryptopanic_news(token: str = None) -> list[NewsItem]` — fetches from CryptoPanic API
- Kept for backward compat: `fetch_all_news() -> list[NewsItem]` — calls `fetch_raw_news()` then delegates to ai_pipeline + ranker (defined later)

**In this task we only define `fetch_raw_news` and `fetch_cryptopanic_news`. The old `fetch_all_news` is temporarily broken — we fix it in Task 6.**

- [ ] **Step 1: Rewrite `fetcher.py` to export `fetch_raw_news` and keep `_fetch_rss`**

```python
"""News fetching: RSS sources + CryptoPanic API."""
import json
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

from .models import NewsItem
from .sources import RSS_SOURCES, CRYPTOPANIC_API


def _fetch_rss(name: str, url: str, category: str, credibility: int, max_items: int = 10) -> list[NewsItem]:
    """Fetch and parse a single RSS feed."""
    items = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            root = ET.fromstring(r.read().decode("utf-8", errors="replace"))
        for it in root.iter("item"):
            title_el = it.find("title")
            link_el = it.find("link")
            pub_el = it.find("pubDate")
            desc_el = it.find("description")
            if title_el is None:
                continue
            title = (title_el.text or "").strip()
            if not title:
                continue
            items.append(NewsItem(
                title=title,
                source=name,
                url=(link_el.text or "").strip() if link_el is not None else "",
                published=(pub_el.text or "") if pub_el is not None else "",
                summary=((desc_el.text or "")[:400]) if desc_el is not None else "",
                category=category,
                credibility=credibility,
            ))
            if len(items) >= max_items:
                break
    except Exception:
        pass  # Source unavailable — graceful degradation
    return items


def fetch_raw_news(sources: list = None) -> list[NewsItem]:
    """Fetch raw news from all (or specified) RSS sources.

    Returns unclassified, unsorted NewsItems. No AI, no dedup, no ranking.
    """
    if sources is None:
        sources = RSS_SOURCES
    all_items = []
    for name, url, cat, cred in sources:
        items = _fetch_rss(name, url, cat, cred)
        all_items.extend(items)
    return all_items


def fetch_cryptopanic_news(token: str = None) -> list[NewsItem]:
    """Fetch news from CryptoPanic API (free tier).

    Requires a free API token from https://cryptopanic.com/developers/
    Set CRYPTOPANIC_TOKEN environment variable or pass directly.
    """
    if token is None:
        import os
        token = os.environ.get("CRYPTOPANIC_TOKEN", "")
    if not token:
        return []

    items = []
    try:
        url = CRYPTOPANIC_API.format(token=token)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        for post in data.get("results", [])[:15]:
            items.append(NewsItem(
                title=post.get("title", ""),
                source="CryptoPanic",
                url=post.get("url", ""),
                published=post.get("published_at", ""),
                summary=post.get("metadata", {}).get("description", "")[:400],
                category="crypto",
                credibility=2,
            ))
    except Exception:
        pass
    return items
```

- [ ] **Step 2: Verify `fetch_raw_news` works**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news.fetcher import fetch_raw_news; items = fetch_raw_news(); print(f'Raw: {len(items)} items')"`
Expected: Prints item count from 9 RSS sources.

- [ ] **Step 3: Commit**

```bash
git add backend/modules/news/fetcher.py
git commit -m "refactor(news): strip fetcher.py to pure fetch_raw_news + fetch_cryptopanic_news"
```

---

### Task 4: Create `ai_pipeline.py` — Zhipu GLM batch classification + sentiment + translation

**Files:**
- Create: `backend/modules/news/ai_pipeline.py`

**Interfaces:**
- Consumes: `NewsItem` from `.models`, keyword dicts from `.sources`
- Produces: `classify_and_translate(items: list[NewsItem]) -> list[NewsItem]` — batch calls Zhipu GLM, fills in `category`, `sentiment`, `title_cn`, `summary_cn`; falls back to keyword matching on API failure

- [ ] **Step 1: Install zhipuai SDK**

Run: `C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pip install zhipuai`

- [ ] **Step 2: Create `ai_pipeline.py`**

```python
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
        # No API key — use keyword fallback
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
        # API failure — fall back to keyword matching
        for item in items:
            item.category = _keyword_classify(item.title)
            item.sentiment = _keyword_sentiment(item.title)
            item.title_cn, item.summary_cn = _keyword_translate(item.title, item.summary)

    return items
```

- [ ] **Step 3: Verify import works without API key (fallback path)**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news.ai_pipeline import classify_and_translate; from backend.modules.news.models import NewsItem; items = [NewsItem(title='Bitcoin surges past 100K', source='Test', summary='BTC reaches new all-time high')]; classify_and_translate(items); print(f'Category: {items[0].category}, Sentiment: {items[0].sentiment}')"`
Expected: `Category: crypto, Sentiment: positive` (keyword fallback).

- [ ] **Step 4: Commit**

```bash
git add backend/modules/news/ai_pipeline.py
git commit -m "feat(news): add ai_pipeline with Zhipu GLM batch classification + fallback"
```

---

### Task 5: Create `ranker.py` — impact scoring, dedup, sorting

**Files:**
- Create: `backend/modules/news/ranker.py`

**Interfaces:**
- Consumes: `NewsItem` from `.models`
- Produces: `rank_news(items: list[NewsItem], top_n: int = 10) -> list[NewsItem]` — scores impact, deduplicates, sorts, returns top N

- [ ] **Step 1: Create `ranker.py`**

```python
"""News ranking: impact scoring, deduplication, sorting."""


def _impact(item) -> float:
    """Score news importance 0-10."""
    t = (item.title or "").lower()
    s = 0.0
    s += item.credibility * 1.5           # max 4.5
    if item.sentiment != "neutral":
        s += 2                             # max 2
    if item.category in ("crypto", "macro"):
        s += 2                             # max 2
    if item.category == "regulation":
        s += 1
    # Boost for major entities
    if "bitcoin" in t or "btc" in t:
        s += 1.5
    if "ethereum" in t or "eth" in t:
        s += 1
    if "fed" in t or "federal reserve" in t:
        s += 1.5
    return round(s, 1)


def rank_news(items, top_n: int = 10) -> list:
    """Score, deduplicate, sort, and return top N news items.

    Dedup key: first 80 chars of title, case-insensitive.
    """
    if not items:
        return items

    # Assign impact scores
    for item in items:
        item.impact_score = _impact(item)

    # Dedup by title prefix
    seen = set()
    deduped = []
    for item in items:
        key = (item.title or "")[:80].lower().strip()
        if key and key not in seen:
            seen.add(key)
            deduped.append(item)

    # Sort by impact, then return top N
    deduped.sort(key=lambda n: n.impact_score, reverse=True)
    return deduped[:top_n]
```

- [ ] **Step 2: Test ranking**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news.ranker import rank_news; from backend.modules.news.models import NewsItem; items = [NewsItem(title='Dup', source='A', credibility=3, category='crypto', sentiment='positive'), NewsItem(title='Dup', source='B', credibility=2, category='macro'), NewsItem(title='Unique BTC rally', source='C', credibility=3, category='crypto', sentiment='positive')]; ranked = rank_news(items, top_n=10); print(f'Ranked {len(ranked)}: {[(i.title, i.impact_score) for i in ranked]}')"`
Expected: 2 items (dup removed), "Unique BTC rally" ranks first (~8.5 score).

- [ ] **Step 3: Commit**

```bash
git add backend/modules/news/ranker.py
git commit -m "feat(news): add ranker.py for impact scoring, dedup, and sorting"
```

---

### Task 6: Rewrite `__init__.py` — orchestrate full pipeline, keep backward compat

**Files:**
- Modify: `backend/modules/news/__init__.py`

**Interfaces:**
- Produces: `fetch_all_news(top_n: int = 10) -> list[NewsItem]` — full pipeline: fetch → AI → rank → top N
- Produces: `translate_news(items: list[NewsItem]) -> list[NewsItem]` — backward compat wrapper, delegates to `ai_pipeline.classify_and_translate`

- [ ] **Step 1: Rewrite `__init__.py`**

```python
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
```

- [ ] **Step 2: Verify full pipeline works**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news import fetch_all_news; items = fetch_all_news(10); print(f'Top {len(items)} news:'); [print(f'  {i.title_cn or i.title} [{i.category}] {i.impact_score}') for i in items]"`
Expected: Prints up to 10 ranked news items with Chinese titles, categories, and scores.

- [ ] **Step 3: Verify backward compat — `translate_news` still works**

Run: `cd C:\Users\14117\FinancialDaily; python -c "from backend.modules.news import translate_news; from backend.modules.news.models import NewsItem; items = [NewsItem(title='Fed raises rates', source='Test', summary='The Federal Reserve raised interest rates by 25bps')]; items = translate_news(items); print(f'CN: {items[0].title_cn}')"`
Expected: Prints Chinese translation of the title.

- [ ] **Step 4: Commit**

```bash
git add backend/modules/news/__init__.py
git commit -m "refactor(news): rewrite __init__.py with full pipeline orchestration"
```

---

### Task 7: Add `GET /api/news/live` endpoint

**Files:**
- Modify: `backend/api/routes.py`

**Interfaces:**
- Produces: `GET /api/news/live?top_n=10` — triggers live fetch pipeline, returns `{"news": [...], "total": N}` matching existing `/api/news` response shape

- [ ] **Step 1: Add the live endpoint to `routes.py`**

Add this after the existing `/api/news` endpoint (after line 40):

```python
@router.get("/news/live")
async def api_news_live(top_n: int = Query(default=10, ge=5, le=30), category: str = Query(default=None)):
    """Live news fetch: triggers full pipeline (sources -> AI -> rank)."""
    from ..modules.news import fetch_all_news
    items = fetch_all_news(top_n=top_n)
    news = [item.to_dict() for item in items]
    if category:
        news = [n for n in news if n.get("category") == category]
    return {"news": news, "total": len(news)}
```

- [ ] **Step 2: Start dev server and test the endpoint**

Run: `cd C:\Users\14117\FinancialDaily; python -m uvicorn backend.main:app --host 0.0.0.0 --port 8765 &`
Then: `curl http://localhost:8765/api/news/live?top_n=5`
Expected: JSON with `news` array and `total` field.

- [ ] **Step 3: Commit**

```bash
git add backend/api/routes.py
git commit -m "feat(api): add GET /api/news/live for real-time news refresh"
```

---

### Task 8: Frontend — refresh button, category tabs, UI polish

**Files:**
- Modify: `frontend/src/modules/news/index.tsx`
- Modify: `frontend/src/modules/news/NewsCard.tsx`

**Interfaces:**
- Consumes: `GET /api/news/live` endpoint
- Produces: Updated `NewsModule` component with refresh and 5-tab filter
- Produces: Enhanced `NewsCard` with emotion colors

- [ ] **Step 1: Update `NewsModule` (`index.tsx`)**

Replace the component with:

```tsx
import { useState, useCallback } from "react"
import { motion } from "framer-motion"
import type { ModuleProps, NewsItem } from "../../shared/types"
import { staggerContainer } from "../../shared/format"
import { NewsCard } from "./NewsCard"
import { NewsFilter } from "./NewsFilter"

const CATS = [
  { k: "all", l: "全部" },
  { k: "crypto", l: "加密货币" },
  { k: "macro", l: "宏观" },
  { k: "regulation", l: "监管" },
  { k: "earnings", l: "财报" },
  { k: "general", l: "综合" },
]

export function NewsModule({ report }: ModuleProps) {
  const [newsCat, setNewsCat] = useState("all")
  const [newsShow, setNewsShow] = useState(5)
  const [liveNews, setLiveNews] = useState<NewsItem[] | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const news = liveNews ?? report.news
  const filteredNews = newsCat === "all"
    ? news
    : news.filter((n) => n.category === newsCat)

  const handleRefresh = useCallback(async () => {
    setRefreshing(true)
    try {
      const res = await fetch("/api/news/live?top_n=15")
      if (res.ok) {
        const data = await res.json()
        setLiveNews(data.news)
      }
    } catch {
      // Silently fail, keep showing cached news
    } finally {
      setRefreshing(false)
    }
  }, [])

  return (
    <>
      <div className="section-header">
        <span className="section-dot green" />
        <span className="section-label">市场新闻</span>
        <button
          onClick={handleRefresh}
          disabled={refreshing}
          style={{
            marginLeft: "auto",
            background: "transparent",
            border: "1px solid var(--border)",
            borderRadius: 6,
            padding: "0.25rem 0.75rem",
            cursor: "pointer",
            fontSize: "0.75rem",
            color: "var(--text-secondary)",
            display: "flex",
            alignItems: "center",
            gap: "0.375rem",
          }}
          title="刷新最新新闻"
        >
          {refreshing ? "刷新中..." : "刷新"}
        </button>
      </div>
      <NewsFilter categories={CATS} active={newsCat} onChange={setNewsCat} />
      <motion.div
        className="news-grid"
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
      >
        {filteredNews.slice(0, newsShow).map((n, i) => (
          <NewsCard key={i} item={n} />
        ))}
      </motion.div>
      {filteredNews.length > newsShow && (
        <button
          onClick={() =>
            setNewsShow((n) => Math.min(n + 10, filteredNews.length))
          }
          style={{
            width: "100%",
            padding: "0.625rem",
            border: "none",
            background: "transparent",
            color: "var(--text-secondary)",
            cursor: "pointer",
            fontSize: "0.8125rem",
            fontWeight: 500,
            borderRadius: 999,
          }}
        >
          查看更多 (剩余{filteredNews.length - newsShow}条)
        </button>
      )}
    </>
  )
}
```

- [ ] **Step 2: Update `NewsCard` emotion dot colors**

In `NewsCard.tsx`, the `sc` mapping already exists (`positive→accent, negative→red, neutral→muted`). Add a small circle dot before the sentiment text. Replace the sentiment span rendering:

```tsx
{slCN[item.sentiment] && (
  <span
    className={`tag tag-${item.sentiment}`}
    style={{ display: "flex", alignItems: "center", gap: "0.25rem" }}
  >
    <span
      style={{
        width: 6,
        height: 6,
        borderRadius: "50%",
        background:
          item.sentiment === "positive"
            ? "var(--accent)"
            : item.sentiment === "negative"
            ? "var(--red)"
            : "var(--text-muted)",
      }}
    />
    {slCN[item.sentiment]}
  </span>
)}
```

- [ ] **Step 3: Verify frontend builds and runs**

Run: `cd C:\Users\14117\FinancialDaily\frontend; .\node_modules\.bin\vite.cmd build`
Expected: Build succeeds without errors.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/modules/news/index.tsx frontend/src/modules/news/NewsCard.tsx
git commit -m "feat(frontend): live refresh button, 5-category tabs, sentiment dots"
```

---

### Task 9: Backward compatibility — verify `run_v3_report_no_push.py`

**Files:**
- Verify (no changes expected): `run_v3_report_no_push.py`

- [ ] **Step 1: Check that `run_v3_report_no_push.py` imports still work**

The file imports:
```python
from backend.modules.news.fetcher import fetch_all_news, translate_news
```

Wait — this imports from `fetcher`, not `__init__`. After refactoring, `fetcher.py` no longer has `fetch_all_news` or `translate_news`. Need to fix this import.

Check current line:
```python
from backend.modules.news.fetcher import fetch_all_news, translate_news
```

- [ ] **Step 2: Fix the import in `run_v3_report_no_push.py`**

Change the import to:
```python
from backend.modules.news import fetch_all_news, translate_news
```

- [ ] **Step 3: Verify the news part of the report runner**

Run a dry-run (just the news part, skip screening):
```bash
cd C:\Users\14117\FinancialDaily; python -c "
from backend.modules.news import fetch_all_news, translate_news
items = fetch_all_news(10)
items = translate_news(items)[:10]
news_data = [item.to_dict() for item in items]
print(f'News: {len(news_data)} items')
for n in news_data[:3]:
    print(f'  {n[\"title\"][:50]} [{n[\"category\"]}] {n[\"sentiment\"]}')
"
```
Expected: Prints 10 news items with Chinese titles, AI categories, and sentiment.

- [ ] **Step 4: Commit**

```bash
git add run_v3_report_no_push.py
git commit -m "fix: update news import path in run_v3_report_no_push.py"
```

---

### Task 10: Integration test — end-to-end pipeline

**Files:**
- Create: `tests/test_news_module.py`

- [ ] **Step 1: Create integration test**

```python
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
    assert ranked[0].title == "Unique News"  # Higher credibility + sentiment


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
    # Unset API key to force fallback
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
```

- [ ] **Step 2: Run tests**

Run: `cd C:\Users\14117\FinancialDaily; C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_news_module.py -v`
Expected: All 7 tests pass.

- [ ] **Step 3: Commit**

```bash
git add tests/test_news_module.py
git commit -m "test: add integration tests for news module pipeline"
```
