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
