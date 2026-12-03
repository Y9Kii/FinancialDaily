# ADR-0011: Weight-Based Scoring + Unified Market State (v10.3)

> Status: accepted | Date: 2026-08-04

## Context

v10.0-10.2 used budget-based tier allocation (S=80, A=40, B=30, C=20, total=170). This was inflexible - indicator adjustments required rebalancing all budgets. Market direction detection had 33% NO_DIRECTION rate, mostly for range-bound assets.

## Decision

1. **Weight multipliers replace budgets**: Sx2.5, Ax2.0, Bx1.0, Cx0.5. An S-tier indicator at 50% score (2.5x0.5=1.25) still beats a B-tier at 100% (1.0x1.0=1.0).

2. **Unified market state detection**: `detect_market_state(df)` returns 5 dimensions (direction, trend_strength, volatility, limit_state, confidence). `detect_direction(df)` uses 3-signal voting (breakout, trend, structure).

3. **Adaptive RSI thresholds**: 5-tier per volatility regime, calibrated from 104-sample OKX backtest. High-vol false signals reduced from 56% to 10%.

4. **Indicator tier adjustments**: B6 EMA bounce promoted to A (most effective entry signal), B4 Volume to B (breakout confirmation), B2 RSI extreme demoted to B (sustained OB/OS in trends), B3 MACD to C (frequent false crosses in trends).

## Consequences

- NO_DIRECTION: 33% -> 0% (all 47 symbols now get a direction)
- Score range: 47-117 (SSS=1, SS=6, S=16, A=37, B=46, C=1)
- Simpler trade type classification (no redundant structure/EMA calls)
