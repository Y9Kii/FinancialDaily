# S/R Detection & Stop-Loss Redesign (v7.3)

> Created: 2026-07-27 | Status: designed

## P0-1: S/R Zone Detection & Scoring

### Problem
Current `detect_sr_levels` treats S/R as exact price lines with 1% clustering tolerance and requires ≥2 touches. This misses valid zones and ignores the consumption effect of repeated testing.

### Design

#### 1. Zone Definition

S/R is a **zone centered on swing-point clusters, with ATR-based width**.

| Parameter | Rule |
|-----------|------|
| Zone center | Median price of clustered swing points |
| Zone width | 1D = 1.5× ATR(1D), 4H = 1.2× ATR(4H), 1H = 0.8× ATR(1H) |
| Cluster tolerance | Two swings in same cluster if distance ≤ half the zone width |
| Formation | ≥2 independent swing points clustered |

**Rationale**: ATR adapts to instrument volatility. BTC at $65K moves more than a penny stock — fixed % is wrong.

#### 2. Valid Touch (Test) Detection

Entering a zone ≠ testing it. A valid touch requires a **price-action confirmation signal**:

| Zone type | Valid signals |
|-----------|---------------|
| Support (long) | Lower wick ≥ 60% of bar range, bullish engulfing, hammer, pierce-then-close-inside |
| Resistance (short) | Upper wick ≥ 60%, bearish engulfing, shooting star, pierce-then-close-inside |

Price passing through without any signal → does NOT count as a test, does NOT consume the zone.

**Rationale** (Beggs, Volman): markets "respect" levels only when price reacts. A wickless close right through is information-free regarding S/R strength.

#### 3. Degradation Curve

Zone effectiveness follows an **inverted-U** curve over successive tests:

```
Strength
  │     ★ T2-T3: peak
  │    / \
  │   /   \
  │  /     \
  │ /       ★ T1: forming   ★ T4-T5: eroding
  │/                     \
──┼────────────────────────────→ Tests
  0   1   2   3   4   5   6+
```

| Tests | State | Interpretation |
|-------|-------|---------------|
| 0 | None | No zone |
| 1 | Forming | Low confidence |
| 2-3 | Confirmed | Strongest |
| 4-5 | Eroding | Breakout probability rises |
| 6+ | Exhausted | Near failure, treat as weak |

**Rationale** (Brooks): every test absorbs some resting orders. By test 6+, supply/demand at that level is largely consumed. Descending triangles and bear flags form this way.

#### 4. C1 Scoring (Zone Quality, max 8)

| Condition | Score |
|-----------|-------|
| 2-3 valid tests, last within 10 bars | 8 |
| 2-3 valid tests, last within 20 bars | 6 |
| 2-3 valid tests, last distant | 4 |
| 4-5 valid tests (eroding) | 3 |
| 1 valid test only (unconfirmed) | 2 |
| 6+ valid tests (exhausted) | 1 |
| No zone formed | 1 |

#### 5. C2 Scoring (Distance to Zone, max 5)

| Condition | Score |
|-----------|-------|
| Entry price inside the zone | 5 |
| Distance ≤ 0.5× ATR from zone edge | 4 |
| Distance ≤ 1.0× ATR | 3 |
| Distance ≤ 2.0× ATR | 2 |
| Distance > 2× ATR | 1 |

---

## P0-3: Composite Stop-Loss Selection

### Problem
Current stop-loss is ATR-primary with swing refinement — but swing points aren't properly evaluated. Need a framework that considers multiple swing candidates and picks the optimal one.

### Design

#### 1. Candidate Collection

Gather swing points from three time windows:

| Source | Window | Weight | Filter |
|--------|--------|--------|--------|
| Daily swing lows/highs | 1D | ×3 | Must have ≥1 valid test |
| 4H swing points | 4H | ×2 | Long: lows only. Short: highs only |
| 1H swing points | 1H | ×1 | Within last 20 bars |

#### 2. Candidate Scoring (max 100, weighted)

| Dimension | Weight | Logic |
|-----------|--------|-------|
| **Risk distance** | 30% | Optimal at 1.5-3.0× ATR from entry. Penalty at <1.0× or >4.0× |
| **Structure quality** | 25% | Double top/bottom +3; swing touches 2-3 +2; EMA confluence +1 |
| **EMA buffer** | 25% | Stop must be below EMA21/55 (long) or above (short). Exactly at EMA edge = max |
| **Timeframe credibility** | 20% | 1D anchor = 3pts, 4H = 2pts, 1H = 1pt |

#### 3. Final Selection

1. Score all candidates
2. **Hard constraint**: distance from entry ≥ 1.0× ATR, else skip
3. Pick highest-scoring candidate
4. If no candidate passes → fallback to 2.0× ATR
5. **Conservative override**: if pure ATR stop (2.0×) is wider than the best candidate, use ATR stop. Never tighten beyond what ATR alone would give.

---

## Implementation Notes

- New file: `backend/analysis/sr_zones.py` — zone detection, touch validation, degradation tracking
- Modify: `backend/analysis/screener.py` — updated C1/C2 scoring functions and stop-loss selection
- Modify: `backend/analysis/indicators.py` — remove old `detect_sr_levels`, keep `detect_swing_points`
- Touch validation uses existing `detect_wicks` and candle pattern functions
- All ATR multipliers configurable via constants at top of module
