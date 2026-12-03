# ADR-0001: Dominant Market Structure Requirement

- **Date**: 2026-07-27
- **Status**: Accepted
- **Replaces**: v6.2 single-pair structure detection

## Context

v6.2 detected market structure by examining ONLY the last 2 swing points. A single HH+HL pair was sufficient to classify a market as "bullish." This produced false positives in ranging or bearish markets where isolated upward bounces were misread as trend reversals.

Example: DOGE on 2026-07-26. EMA showed clear bearish alignment (200>100>55>21), price below all EMAs. But a single HH+HL pair from a dead-cat bounce caused the system to recommend DOGE as #1 SS LONG.

## Decision

Market structure now requires:
1. >=2 consecutive HH+HL (or LH+LL) pairs from swing points
2. Dominant direction ratio >=60%
3. Single pair = neutral (insufficient evidence)

## Consequences

- DOGE and 7 other symbols correctly shifted from "long/short" to "wait"
- Fewer false positives; system now errs on the side of "insufficient evidence"
- Risk: may miss early trend reversals. Mitigated by EMA alignment providing independent direction signal.
