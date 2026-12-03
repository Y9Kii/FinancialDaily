# ADR-0007: Multi-Source Crypto Data with Graceful Degradation

> Status: accepted | Date: 2026-07-27

## Context

Binance API is intermittently blocked in China (SSL EOF errors). Single-source dependency caused daily report generation to fail entirely when Binance was unavailable.

## Decision

Implemented multi-source data layer with automatic fallback:

**Priority**: OKX > Binance > CoinGecko > CoinMarketCap

### Why OKX primary
- Equal speed (555ms vs 531ms for batch prices)
- Equal accuracy (0.007% price deviation vs Binance)
- 100% stability under rapid requests
- Rarely blocked in China
- Full intraday OHLCV (all timeframes)
- No API key required

### Fallback chain
1. OKX: batch tickers + klines (primary)
2. Binance: klines with cache (secondary, may be blocked)
3. CoinGecko: simple/price + daily OHLCV (tertiary, rate-limited)
4. Cached OHLCV close prices (final fallback)

## Consequences

- Report never fails due to single API outage
- 55+ crypto prices fetched in ~5s (OKX batch)
- 24h change correctly computed (open24h, not sodUtc8)
- Cache refresh gracefully degrades when source unavailable
