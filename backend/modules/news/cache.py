"""In-memory TTL cache for news pipeline results."""
import time
from collections import OrderedDict

# Max cache entries before evicting oldest
MAX_ENTRIES = 20

_cache: OrderedDict = OrderedDict()


def _make_key(top_n: int, category: str | None) -> str:
    return f"n{top_n}_c{category or 'all'}"


def get(top_n: int, category: str | None = None) -> list | None:
    """Return cached news list if fresh, else None."""
    key = _make_key(top_n, category)
    entry = _cache.get(key)
    if entry is None:
        return None
    items, expires_at = entry
    if time.time() < expires_at:
        return items
    # Expired - remove
    del _cache[key]
    return None


def set(top_n: int, items: list, category: str | None = None, ttl: int = 300):
    """Cache news list with TTL in seconds (default 5 min)."""
    key = _make_key(top_n, category)
    _cache[key] = (items, time.time() + ttl)
    # Evict oldest if over limit
    while len(_cache) > MAX_ENTRIES:
        _cache.popitem(last=False)


def clear():
    """Clear all cached entries."""
    _cache.clear()
