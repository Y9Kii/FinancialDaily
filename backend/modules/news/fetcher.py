"""News aggregation: 6 sources -> top 10 impactful items, Chinese condensed."""
import json, time, urllib.request, urllib.error, xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime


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


RSS_SOURCES = [
    ("CoinDesk", "https://feeds.feedburner.com/coindesk", "crypto", 3),
    ("CoinTelegraph", "https://cointelegraph.com/rss", "crypto", 3),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss", "macro", 3),
    ("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114", "macro", 3),
    ("Yahoo Finance", "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US", "macro", 2),
]

POS_WORDS = ["surge","rally","jump","soar","rise","gain","record","break","bull","boost","beat","high","green"]
NEG_WORDS = ["crash","plunge","drop","fall","sink","fear","bear","loss","layoff","ban","probe","investigation","warn","risk"]
CRYPTO_KW = ["bitcoin","btc","ethereum","eth","crypto","blockchain","defi","nft","token","coin","binance","solana","xrp"]
MACRO_KW = ["fed","gdp","inflation","rate","job","employment","cpi","ppi","treasury","yield","recession"]
EARNINGS_KW = ["earnings","revenue","profit","quarter","q1","q2","q3","q4","fiscal","report","guidance"]
REG_KW = ["sec","cfc","regulation","ban","lawsuit","court","legal","regulator","compliance","enforcement"]


def _fetch_rss(name, url, category, credibility):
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
            if title_el is None: continue
            title = (title_el.text or "").strip()
            if not title: continue
            items.append(NewsItem(
                title=title, source=name,
                url=(link_el.text or "").strip() if link_el is not None else "",
                published=(pub_el.text or "") if pub_el is not None else "",
                summary=((desc_el.text or "")[:400]) if desc_el is not None else "",
                category=category, credibility=credibility,
            ))
            if len(items) >= 10: break
    except Exception as e:
        pass
    return items


def _classify(title):
    t = title.lower()
    if any(k in t for k in REG_KW): return "regulation"
    if any(k in t for k in EARNINGS_KW): return "earnings"
    if any(k in t for k in MACRO_KW): return "macro"
    if any(k in t for k in CRYPTO_KW): return "crypto"
    return "general"


def _sentiment(title):
    t = title.lower()
    p = sum(1 for w in POS_WORDS if w in t)
    n = sum(1 for w in NEG_WORDS if w in t)
    if p > n * 2: return "positive"
    if n > p * 2: return "negative"
    return "neutral"


def _impact(item):
    """Score news importance 0-10."""
    s = 0
    s += item.credibility * 1.5  # max 4.5
    if item.sentiment != "neutral": s += 2  # max 2
    if item.category in ("crypto", "macro"): s += 2  # max 2
    if item.category == "regulation": s += 1
    # Boost for major coins/exchanges mentioned
    t = item.title.lower()
    if "bitcoin" in t or "btc" in t: s += 1.5
    if "ethereum" in t or "eth" in t: s += 1
    if "fed" in t or "federal reserve" in t: s += 1.5
    return round(s, 1)


def fetch_all_news():
    all_items = []
    for name, url, cat, cred in RSS_SOURCES:
        items = _fetch_rss(name, url, cat, cred)
        all_items.extend(items)

    # Classify + sentiment
    for item in all_items:
        if item.category == "general": item.category = _classify(item.title)
        item.sentiment = _sentiment(item.title)
        item.impact_score = _impact(item)

    # Dedup
    seen = set(); deduped = []
    for item in all_items:
        key = item.title[:80].lower().strip()
        if key and key not in seen: seen.add(key); deduped.append(item)

    # Sort by impact, take top 15 (will translate and trim to 10)
    deduped.sort(key=lambda n: n.impact_score, reverse=True)
    top = deduped[:15]
    print(f"  Selected top {len(top)} from {len(all_items)} (deduped from {len(deduped)})")
    return top


def translate_news(items):
    """Translate titles to Chinese + generate condensed summaries."""
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        return items  # no translator, return untranslated
    t = GoogleTranslator(source='en', target='zh-CN')
    for i, item in enumerate(items):
        try:
            item.title_cn = t.translate(item.title)
            # Generate condensed summary: title translation + source
            raw = item.summary[:300] if item.summary else item.title
            item.summary_cn = t.translate(raw)[:120]
        except:
            item.title_cn = item.title
            item.summary_cn = item.summary[:120]
    return items
