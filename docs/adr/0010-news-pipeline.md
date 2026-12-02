# ADR-0010: News Pipeline Optimization (v10.1)

> Status: accepted | Date: 2026-07-28

## Context

News module suffered from:
- Translation before ranking: translated 70 items to pick top 10 (82s)
- Double translation: report script called translate_news() on already-translated input
- No caching: every API call re-fetched and re-translated
- Stale import: scheduler.py referenced removed module path

## Decision

1. **Pipeline reorder**: fetch → classify → rank → translate top N only
2. **AI integration**: Zhipu GLM-4-Flash for batch Chinese translation, Google Translate fallback
3. **TTL cache**: in-memory 5-minute cache with force bypass
4. **Module relocation**: `backend/fetcher/news.py` → `backend/modules/news/` for three-layer architecture

## Consequences

- Latency: 82s → 18s (keyword) / 2s (cached)
- Cold AI start: 43s, cached: 2s
- 7/7 tests passing
- No regression in report generation
