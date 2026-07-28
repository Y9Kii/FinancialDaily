# ADR-0006: Structural TP/SL/RR with Hard Gate

> Status: accepted | Date: 2026-07-27

## Context

v7.3 used ATR-primary stop-loss with swing refinement, but stops were too wide (10-68% of entry) and R:R routinely fell below 1.0. The system prioritized "safety" over reward/risk viability.

## Decision

1. **Hard RR gate**: RR_TP2 < 1.5 → skip symbol entirely. RR is a judge of trade viability, not a parameter to optimize.
2. **SL 4 priorities**: entry bar extreme → 1H swing → 4H swing → 1.2× ATR fallback
3. **Three-segment structural TP**:
   - TP1: fixed 1.5R, exit 35% (locks profit, covers costs)
   - TP2: nearest structural target (swing high/low within 1.5-5× ATR), exit 50%
   - TP3: far structural target (5-8× ATR), exit 15% (aspirational)
4. **Symmetric SL×TP2 pairing**: both draw from multi-TF swing pool, enumerate all pairs, pick best RR
5. **Position sizing**: wider stop → proportionally smaller position (risk constant)
6. **Bar-window limits**: 1H=120, 4H=80, 1D=40 bars for swing candidates (keeps targets within relevant timeframe)

## Consequences

- Scored picks: 40 (was 29 before symmetric pairing)
- RR range: 1.5-10+ (was 0.1-2.3)
- MSFT, LLY, TSLA, AMZN now pass gate with near structural targets
- GOOGL correctly filtered: price near range lows, no viable RR for short
- BTC back in scoring with R:R=6.2
