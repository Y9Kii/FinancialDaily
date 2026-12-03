# ADR-0002: Per-Timeframe Regime Detection

- **Date**: 2026-07-27
- **Status**: Accepted

## Context

v7.1 classified all non-trending markets as "neutral/wait." This conflated two fundamentally different states:
1. **Ranging**: price oscillating within a defined band (mean reversion works, trend following doesn't)
2. **Mixed signals**: some bullish, some bearish indicators

Furthermore, regime is timeframe-dependent: 4H ranging can contain 15M trending moves. The system treated "direction" as a symbol-level property, not a timeframe-level one.

## Decision

Each timeframe is independently classified into trending/ranging/transitional via `detect_regime()`. Detection uses EMA ordering, ADX strength, and price range analysis. 2+ ranging TFs trigger position reduction (-60%) and RANGING risk tag.

## Consequences

- More accurate trade context: "ranging 4H, trending 15M" = scalp only, no swing trades
- Positioning automatically adjusts to regime uncertainty
- Risk tag RANGING now triggered by actual regime, not just ADX<20
