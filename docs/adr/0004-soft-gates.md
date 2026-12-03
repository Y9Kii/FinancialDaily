# ADR-0004: Soft Gate System (No Hard Exclusion)

- **Date**: 2026-07-27
- **Status**: Accepted
- **Replaces**: v6.2 hard gate exclusion

## Context

v6.2 used hard gates: ADX<15 -> excluded, ATR>7% -> excluded, R:R<1.0 -> excluded. Excluded symbols were hidden from the report entirely. The user explicitly requested: "排除规则仅限极端情况提示，不能过于严格，避免0通过率，且被排除的标的同样可以显示出来，更改ui提醒我他是被排除的，给我风险提示就好。"

## Decision

All gates converted to soft tags + penalties:
- RANGING, POOR_RR, MTF_CONFLICT, EXTREME_VOL, CORR_RISK, LONG_BIAS
- Symbols ALWAYS displayed (including score=0 and wait direction)
- Frontend shows risk tags as colored badges
- Position sizing reduced for higher-risk situations

## Consequences

- Report now shows 34 symbols (including 8 "wait" picks) vs ~10 before
- User can see WHY a symbol isn't recommended instead of it being invisible
- Risk of information overload; mitigated by grade-based sorting (SSS first, wait last)
