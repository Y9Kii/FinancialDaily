# ADR-0012: Dual-Directory Scoring Architecture (trend/ vs range/)

**Status:** Accepted
**Date:** 2026-08-04
**Deciders:** Scoring admin + main window

## Context

The scoring system supports two market regimes (trend and range), each requiring different indicator logic. Initially, all scoring was done with trend-market logic and only the indicator weights differed (via `TREND_WEIGHTS` vs `RANGE_WEIGHTS`). However, several indicators require fundamentally different scoring logic in range markets (e.g., RSI extreme is a trap in trends but the primary signal in ranges).

## Decision

Split the scoring codebase into two parallel directories with identical structure:

```
scoring/trend/   ← trend-market scoring functions
scoring/range/   ← range-market scoring functions (same filenames)
```

Each directory contains the same set of files (`structure.py`, `ema.py`, `adx.py`, etc.), but with market-appropriate implementations. A routing layer (`orchestrator.py`) dispatches to the correct pipeline based on market state detection.

## Alternatives Considered

1. **Single file with `market_type` parameter** — simpler but mixes trend and range logic in the same functions, making changes to one market risky for the other.
2. **Dual functions in same files** (e.g., `_score_trend_structure` + `_score_range_structure` in `trend.py`) — keeps related logic together but creates large files and still risks cross-contamination.
3. **Separate directories** (chosen) — maximum isolation, zero regression risk when modifying one market's logic.

## Consequences

- **Positive:** Changes to range scoring cannot affect trend scoring. Directory structure self-documents which indicators have market-specific logic. Easy to see at a glance which range files are still placeholders.
- **Negative:** 10 files per directory × 2 = 20 files total (vs 7 flat files before). Some code duplication in files that currently share logic (ema.py, mtf.py, volume.py). These are acceptable costs for the isolation benefit.
