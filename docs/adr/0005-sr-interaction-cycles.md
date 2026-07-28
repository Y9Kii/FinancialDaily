# ADR-0005: S/R Detection via Interaction-Cycle Tracking

> Status: accepted | Date: 2026-07-27

## Context

v7.2 S/R detection (`detect_sr_levels`) used bar-zone overlap counting: any bar whose high/low touched a price cluster counted as a "touch." This caused:

- Single price traversals counted as multiple touches
- No distinction between "testing" a zone vs "breaking through" it
- BTC showing 21 "tests" when most were a single trend leg passing through

## Decision

Redesigned S/R detection around **interaction cycles**:

1. **Zone definition**: ATR-bounded price ranges (not single lines), centered on swing-point clusters
2. **Interaction cycle**: approach → contact → reaction → respect. A valid test requires price entering from one side, showing a reversal signal, and exiting the same side
3. **Break detection**: price exits the far side of the zone, confirmed by next bar body outside
4. **Zone flipping**: broken support becomes resistance (and vice versa)
5. **Zombie filtering**: zones with no interaction in 50 bars (per TF) are discarded
6. **Multi-TF fusion**: 1D/4H/1H zones detected independently, then aligned by center proximity (1× ATR), merged with intersection boundaries

## Consequences

- BTC: 21 tests → 11 tests + 1 break (accurate)
- BNB: clear triple-aligned support zone at $560-$579 with 6 tests, 0 breaks
- C1 scoring now uses degradation curve (peaks at 2-3 tests, erodes 4-5, exhausted 6+)
- C2 scoring uses ATR-based distance to zone edge
