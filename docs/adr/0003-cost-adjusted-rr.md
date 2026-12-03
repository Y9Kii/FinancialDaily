# ADR-0003: Cost-Adjusted R:R with Hard Penalty

- **Date**: 2026-07-27
- **Status**: Accepted
- **Replaces**: v6.2 gross R:R scoring

## Context

v6.2 used gross R:R (entry to target / entry to stop) without any cost deduction. A 1.5:1 R:R with 0.2% round-trip crypto fees is actually ~1.3:1 net. The R:R gate at 1.0:1 was too lenient, and the penalty for falling below the trade type's minimum was only a score deduction (2/7 points for C3), not a meaningful deterrent.

Per trading-strategy-review skill (F1 finding): zero transaction cost modeling is a Critical failure mode that invalidates all R:R calculations.

## Decision

1. R:R computed net of costs: crypto 0.2%, stocks 0.1% round-trip
2. R:R below trade type minimum = -10 hard penalty (not just score deduction)
3. POOR_RR tag added to risk_tags for frontend visibility

## Consequences

- All R:R values now 0.1-0.2% lower than before
- Many previously "acceptable" trades now flagged as POOR_RR
- Trade type minimums unchanged (1.5:1 for SSS, up to 5.0:1 for B)
