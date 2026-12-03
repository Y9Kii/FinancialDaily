# ADR-0009: Tier-Weighted Scoring System (v10.0)

> Status: accepted | Date: 2026-07-28

## Context

v8.x used fixed category weights (Trend=35, Momentum=25, Position=20, Risk=15, Context=5) with a 100-point cap. This caused:
- Score compression at the top (many symbols clustering at 50-70)
- No differentiation between "critical" and "nice to have" indicators
- Hard RR gate (<1.5 skip) filtered too aggressively after P1 became mandatory
- Adding new indicators required rebalancing all weights

## Decision

Replaced flat category weights with tier-weighted priority system:

| Tier | Weight | Indicators | Meaning |
|------|--------|------------|---------|
| **S** | ×2.0 | A1-A4, C1, C3 | Must have: trend structure, R:R |
| **A** | ×1.5 | A3, B2, B4, C1, D1 | Important: ADX, RSI extreme, volume |
| **B** | ×1.0 | B1, B3, B5, B6, C2 | Enhancing: RSI slope, MACD, wicks, EMA bounce |
| **C** | ×0.5 | E1-E3, D2 | Context: funding, BTC correlation, sentiment |

**EX gates**: 5 conditions that warn instead of eliminate:
- POOR_RR, EXTREME_VOL, EXTREME_ADX, OVERCROWDED, EXTREME_RSI

**Unbounded scoring**: removed 100-point cap.

## Consequences

- Score range: 0-102.8 (was 0-70)
- SSS grade: 4 symbols (was 0-1)
- EX flagged: 33% of picks (marked but not eliminated)
- New indicators: B5 Wick Quality, B6 EMA Bounce
- RR<1.5 no longer skips — marks EX instead (override ADR-0006)
