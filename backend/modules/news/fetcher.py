"""News fetching: RSS sources + CryptoPanic API."""
import json
import os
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
        pass  # Source unavailable -- graceful degradation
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
