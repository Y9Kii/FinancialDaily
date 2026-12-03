# News Module Redesign

> 2026-07-28 | Status: Approved

## Overview

Upgrade the news module from a single-file RSS aggregator (part of daily report) into an independent live news panel with AI-powered classification, sentiment analysis, and translation.

## File Structure

```
backend/modules/news/
├── __init__.py       # Public API: fetch_all_news(), translate_news()
├── models.py         # NewsItem dataclass + to_dict()
├── sources.py        # RSS_SOURCES list + keyword dictionaries
├── fetcher.py        # RSS fetching + XML parsing, no classification/ranking
├── ai_pipeline.py    # Zhipu GLM: classification + sentiment + translation (batch)
├── ranker.py         # Impact scoring, dedup, sort Top N
```

Backward compatibility: `fetch_all_news` and `translate_news` keep same signatures. `run_v3_report_no_push.py` requires zero changes.

## News Sources

### Retained (5)
| Source | Domain | Credibility |
|--------|--------|-------------|
| CoinDesk | crypto | 3 |
| CoinTelegraph | crypto | 3 |
| Bloomberg | macro | 3 |
| CNBC | macro | 3 |
| Yahoo Finance | macro | 2 |

### New RSS (5)
| Source | Domain | Credibility | Notes |
|--------|--------|-------------|-------|
| WSJ | macro | 3 | Wall Street Journal markets |
| Jin10 | macro+crypto | 2 | Domestic accessible, flash news |
| Reuters | macro | 3 | Wire service, broad coverage |
| Decrypt | crypto | 3 | Web3 focused |
| The Block | crypto | 3 | Deep crypto reporting |

### New Real-time API (1)
| Source | Type | Credibility | Notes |
|--------|------|-------------|-------|
| CryptoPanic | crypto aggregator | 2 | Free tier, real-time, multi-source, built-in sentiment |

Total: 11 sources.

### Fallback
If Jin10 RSS is blocked in China, use NewsAPI free tier (100 req/day, accessible without VPN).

## AI Pipeline (Zhipu GLM)

**Single batch call** per news cycle: after fetching and deduplication, send up to 20 headlines + summaries to one API call. Batch response parsed into per-item results.

**Input:** `[{title, summary}, ...]` (English)

**Output:**
```
{
    "category": "crypto" | "macro" | "regulation" | "earnings" | "general",
    "sentiment": "positive" | "negative" | "neutral",
    "title_cn": "Simplified Chinese title",
    "summary_cn": "Chinese summary <= 120 chars"
}
```

**Degradation:** If API fails (rate limit, timeout), fall back to existing keyword-based classification + sentiment. Translation falls back to Google Translate (deep_translator, already installed).

## Classification Categories

| Tag | Meaning | Examples |
|-----|---------|----------|
| crypto | Cryptocurrency | BTC, ETH, exchange news, DeFi |
| macro | Macroeconomics | Fed rate decisions, GDP, CPI, central bank speeches |
| regulation | Regulatory policy | SEC lawsuits, crypto bills, compliance |
| earnings | Earnings reports | Quarterly results, Coinbase revenue, MSTR holdings |
| general | Other | Anything not in above categories |

## Frontend Changes

| Feature | Details |
|---------|---------|
| Refresh button | Triggers `GET /api/news/live` for real-time fetch |
| Sentiment colors | Green dot = positive, red = negative, grey = neutral on cards |
| Category tabs | 5 tabs: crypto / macro / regulation / earnings / general |
| Detail modal | Click card to expand full summary + source link |

## API Endpoints

- `GET /api/news` — existing, reads from cached report JSON
- `GET /api/news/live` — new, triggers live fetch pipeline (sources → AI → rank → return)

## Testing

Each sub-module testable independently:
- `sources.py` — verify URL accessibility
- `fetcher.py` — mock RSS responses, verify parse output
- `ai_pipeline.py` — mock GLM responses, verify fallback
- `ranker.py` — input scored items, verify sort order and dedup

## Integration

- `run_v3_report_no_push.py` continues calling `fetch_all_news()` + `translate_news()` — no changes needed
- `__init__.py` exports same two function names
- Frontend `NewsItem` type already compatible with current format
