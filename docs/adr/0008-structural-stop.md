# ADR-0008: Structural Stop-Loss (Nearest Effective Level)

> Status: accepted | Date: 2026-07-28

## Context

The P1 stop-loss selection went through multiple iterations:
1. Single candle extreme (too narrow, used unfinished bars)
2. Deepest swing low/high in ATR range (picked ancient levels from previous cycles)
3. Trend-start swing point (first HL/LH in sequence — too deep, killed all RR)
4. EMA + structure scored multi-candidate (scores couldn't differentiate)

All versions either picked stops too far (killing RR) or fell back to non-structural tight stops.

## Decision

**P1 = nearest effective structural level**: the closest swing point that has been respected by the market.

- For longs: nearest swing LOW that is part of a Higher Low sequence (HL confirmed)
- For shorts: nearest swing HIGH that is part of a Lower High sequence (LH confirmed)
- Fallback: if no HL/LH exists, use nearest swing point overall
- Per-TF ATR filtering (1H=5x, 4H=8x)
- Bar-window limited (60 bars per TF)
- P1 is mandatory — if it can't produce RR>=1.5, the trade is rejected (no fallback to P2-P4)

## Consequences

- BNB SL: from $634 (trend start) to $592 (nearest LH at $579 area) — RR viable again
- 18 trades pass RR gate (was 0 with trend-start, was 40+ with P2 fallback)
- All passing trades use genuine structural stops, not tight noise-level ones
- System is honest: rejects trades where structure doesn't support viable RR
