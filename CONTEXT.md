# Financial Daily -- Domain Glossary

> v10.3 | Last updated: 2026-08-04
> Cross-reference: docs/architecture/0_PROJECT_ARCHITECTURE.md

---

## Core Concepts

### Market Structure (å¸åºç»æ)
The sequence of swing highs (SH) and swing lows (SL) on a price chart. Detected via local extrema within +/- 5 bars.

- **Bullish structure**: >=2 consecutive Higher High (HH) + Higher Low (HL) pairs, dominant ratio >=60%
- **Bearish structure**: >=2 consecutive Lower High (LH) + Lower Low (LL) pairs, dominant ratio >=60%
- **Neutral**: insufficient pairs, mixed signals, or ratio <60%
- **Single pair is NOT sufficient** to confirm trend direction. This is a v7.2 correction from the v6.2 logic that accepted any HH+HL as bullish.

### Market Regime (å¸åºåºé´)
Each timeframe independently classified into one of three regimes:

| Regime | EMA | ADX | Price Action | Strategy |
|--------|-----|-----|-------------|----------|
| **Trending** | Ordered (21>55>100 or reverse) | >=25 | Clear swing sequence | Trend following |
| **Ranging** | Entangled/flat | <25 | Oscillating within band | Mean reversion / avoid |
| **Transitional** | Partial order | 20-25 | Mixed signals | Wait for confirmation |

A 4H ranging market may contain a 15M trending move. Regime is per-timeframe, not per-symbol.

### EMA Alignment (åçº¿æå)
21/55/100/200-period exponential moving averages.

- **Bullish**: 21 > 55 > 100 > 200 (all four in order)
- **Bearish**: 21 < 55 < 100 < 200
- **Neutral/Entangled**: any other ordering
- **Warmup**: EMA200 needs 400-500 bars to converge to reliable value. v7.2 fetches 1095 daily bars to ensure this.
- Timeframe weights: 1D x1.5, 4H x1.2, 1H x1.0 (v7.1 MTF system)

### Multi-Timeframe System (å¤å¨æä½ç³»)
NOT a holding-period system. It layers favorable conditions to increase entry win rate:

| Cycle | Timeframe | Role |
|-------|-----------|------|
| Environment | 1D + 4H | Confirm big-picture conditions. Overlay favorable factors. |
| Trading | 1H | Confirm price structure and pattern validity. |
| Entry | 5M + 15M | Find micro-level optimal entry timing for better R:R. |

All three must be present. Missing any = no trade.

### RSI (Relative Strength Index)
14-period Wilder-smoothed RSI. v7.2 usage:

- **Extreme zones** (B2 indicator, 0-7 pts): RSI < 25/30/35 for long trigger, > 75/70/65 for short. Higher TF gets higher weight.
- **RSI Slope** (B1 indicator, 0-8 pts): Linear regression slope over 5 bars, direction-aligned = positive.
- **RSI Headwind** (B2b penalty): Long + 1H RSI > 55 => -3 pts (elevated RSI is resistance for longs). Short + 1H RSI < 45 => -3 pts.
- Timeframe weights: 1D x3, 4H x4, 1H x3 (sum=10, normalized to 0-8).

### ADX (Average Directional Index)
14-period. Measures trend strength ONLY, not direction. v7.2 usage:

| ADX | Score | Classification |
|-----|-------|---------------|
| >=40 | 8/8 | Extreme trend |
| >=30 | 6/8 | Strong |
| >=25 | 4/8 | Clear |
| >=20 | 2/8 | Weak |
| <20 | 0/8 | Ranging (triggers RANGING risk tag) |

### R:R (Risk:Reward Ratio)
v7.2: Net R:R after trading costs deducted.

- Crypto: reward net of 0.2% round-trip cost
- Stocks: reward net of 0.1% round-trip cost
- Each trade type has a minimum R:R requirement (1.5:1 for SSS, up to 5.0:1 for B)
- R:R below trade type minimum => -10 penalty + POOR_RR tag (v7.2: strengthened from score-only to hard penalty)

### Trade Type (äº¤æç±»å)
16 combinations from Trend Alignment (4) x Entry Mode (4):

**Trend Alignment**:
- é¡ºå¤§é¡ºå° (Follow big + follow small): safest
- é¡ºå¤§éå° (Follow big + counter small): best R:R (buying dips in uptrend)
- é¡ºå°éå¤§ (Counter big + follow small): high risk, requires higher R:R
- éå¤§éå° (Counter both): excluded

**Entry Mode**:
- å¤§å³å°å³: all confirmed, safest entry
- å¤§å³å°å·¦: big confirmed, small anticipatory
- å¤§å·¦å°å³: big anticipatory, small confirmed (highest R:R potential)
- å¤§å·¦å°å·¦: all anticipatory, highest risk

Each cell in the 4x4 matrix maps to: risk grade (SSS/SS/S/A/B), position %, R:R multiplier, entry coefficient.

### Soft Gates (è½¯é¨æ§)
v7.2: No hard exclusion. Risk tags + score penalties instead.

| Tag | Trigger | Effect |
|-----|---------|--------|
| RANGING | ADX<20 or 2+ TFs ranging | Position -60%, trend mode flagged |
| POOR_RR | R:R < trade type minimum | -10 pts |
| MTF_CONFLICT | 0/3 TFs aligned | Warning only |
| CORR_RISK | 8+ same-direction picks | Position -40% |
| LONG_BIAS | 80%+ longs in picks | Warning only |

### Position Sizing (ä»ä½)
Multi-factor: base_position x volatility_scalar x correlation_discount.

- Base: from 16-type table (0.3% to 2.0%)
- Volatility scalar: 12% annual vol target / instrument daily vol
- Correlation discount: x0.6 when CORR_RISK triggered
- Ranging discount: x0.4 when 2+ TFs ranging
- Single-position cap: 20% NAV

### Divergence (èç¦»)
Price vs RSI over 50-bar lookback. Bullish divergence (price LL, RSI HL) for longs. Bearish divergence (price HH, RSI LH) for shorts. v7.2: merged into MACD indicator B3.

### Volatility (ATR%)
ATR(14) / price on 1D.

| ATR% | Score | Classification |
|------|-------|---------------|
| 2-4% | 4/4 | Optimal |
| <2% or 4-5% | 3/4 | Acceptable |
| 5-7% | 1/4 | High |
| >7% | 0/4 | Extreme (triggers EXTREME_VOL) |

### Funding Rate (èµéè´¹ç)
8-hour perpetual swap funding. v7.2: fetched live from Binance futures API. Normal: +/-0.05%. Extreme >0.1% scores 0 and triggers OVERCROWDED warning.

---


## S/R Zone System (v8.0)

### Interaction Cycle
A complete price-zone interaction: approach, contact, reaction, respect. A valid test requires price entering from one side, showing a reversal signal, and exiting the same side. Price traversing through the zone and exiting the far side = 1 break.

### Zone Definition
ATR-bounded price range centered on swing-point clusters. Width = ATR * multiplier (1D=1.5x, 4H=1.2x, 1H=0.8x). Requires >=2 swing points to form.

### Zone Flipping
Support broken through (price now below) flips to resistance, and vice versa. Flipped zones get fresh test/break counters. Zombie filter: no interaction in 50+ bars -> discarded.

### Multi-TF Fusion
Zones detected independently per TF. Aligned if centers within 1x ATR. Merge: intersection of boundaries, strength multiplied (2TF=1.5x, 3TF=2.0x).

## TP/SL/RR System (v8.1)

### Hard RR Gate
RR_TP2 < 1.5: skip symbol entirely. RR judges viability, doesn't tune parameters.

### SL Selection
1) Entry bar extreme 2) 1H swing 3) 4H swing 4) 1.2x ATR fallback.

### Three-Segment TP
- TP1: fixed 1.5R, exit 35%. Stop to breakeven after trigger.
- TP2: nearest structural target (1.5-5x ATR), exit 50%.
- TP3: far structural target (5-8x ATR), exit 15%.

### Symmetric SL x TP2 Pairing
All SL and TP2 candidates paired across timeframes, best RR selected. Bar-window limits keep targets within trading horizon.


## Structural Stop-Loss (v8.3)

### P1: Nearest Effective Level
Stop is placed at the closest swing point that has been respected by the market:
- Long: nearest swing LOW that is part of a HL (Higher Low) sequence
- Short: nearest swing HIGH that is part of a LH (Lower High) sequence
- Per-TF ATR filtering, bar-window limited
- Mandatory: no fallback to non-structural tight stops
- If P1 + best TP2 cannot reach RR>=1.5, the trade is rejected entirely

### Rationale
A structural stop must invalidate the trade thesis. The nearest respected level is the first point where the market proved the trend. Deeper levels from previous cycles are not the current trade's invalidation point.


## Tier-Weighted Scoring (v10.0)

### S/A/B/C Priority Tiers
Replaced flat category weights with priority tiers:
- S-tier (x2.0): Must-have indicators (trend structure, R:R)
- A-tier (x1.5): Important indicators (ADX, RSI extreme, volume)
- B-tier (x1.0): Enhancing indicators (RSI slope, MACD, wicks, EMA bounce)
- C-tier (x0.5): Context indicators (funding, BTC correlation, sentiment)

### EX Hard Gates
Soft warnings replacing hard elimination. Five conditions:
POOR_RR, EXTREME_VOL, EXTREME_ADX, OVERCROWDED, EXTREME_RSI.
Flagged but still scored.

### New Indicators (v10.0)
- B5 Wick Quality: Pin bar detection at S/R zones
- B6 EMA Bounce: Multi-EMA touch confirmation

## News Pipeline (v10.1)

### Optimized Flow
fetch RSS (10 sources) -> classify by keyword -> rank by impact -> translate top N only

### AI Translation
Zhipu GLM-4-Flash batch translation, Google Translate fallback.
TTL cache (5min) with force bypass.

## Weight-Based Scoring (v10.3)

### Tier Weights
Sx2.5, Ax2.0, Bx1.0, Cx0.5. Replaced budget-based allocation.
Formula: total = sum(indicator_raw_score x trend_market_tier_weight)

### Market State Detection
detect_market_state(df): 5-dimension unified diagnosis.
detect_direction(df): 3-signal voting (breakout+trend+structure).
NO_DIRECTION reduced from 33% to 0%.

### Adaptive RSI
5-tier thresholds per volatility regime, based on 104-sample backtest.

### Grade Thresholds
SSS>=117, SS>=113, S>=106, A>=90, B>=60, C<60

## Multi-Source Data (v8.2)

Priority: OKX > Binance > CoinGecko > cached OHLCV. OKX primary for equal speed/accuracy and China reliability.

## Scoring Engine (v7.2)

### Architecture
```
score_symbol() -> Scorecard
  |
  +-- Direction: Structure (dominant >=2 pairs, >=60%) OR EMA alignment
  +-- Regime: detect_regime() per TF -> trending/ranging/transitional
  +-- Trade Type: 16-type classification with regime adjustment
  +-- Trade Levels: entry/stop/target with cost-adjusted R:R
  +-- 17 Indicators: 5 categories, MTF-weighted, 0-100 scale
  +-- Penalties: R:R gate (-10), RSI headwind (-3)
  +-- Final Grade: blended (70% score + 30% trade type base)
  +-- Narratives: trade_logic, bear_case, invalidation
```

### Indicator Table (17 indicators, 0-100)

| # | Name | Category | Max | MTF |
|---|------|----------|-----|-----|
| A1 | Market Structure | Trend | 12 | 1Dx1.5, 4Hx1.2 |
| A2 | EMA Alignment | Trend | 10 | Same |
| A3 | ADX | Trend | 8 | 1D only |
| A4 | MTF Consistency | Trend | 5 | Composite |
| B1 | RSI Slope | Momentum | 8 | 1D+4H+1H |
| B2 | RSI Extreme | Momentum | 7 | Same |
| B2b | RSI Headwind | Momentum | -3 | 1H penalty |
| B3 | MACD | Momentum | 6 | 4H+1H |
| B4 | Volume | Momentum | 4 | Major coins only |
| C1 | S/R Quality | Position | 8 | 1D |
| C2 | Distance to S/R | Position | 5 | 1D |
| C3 | R:R (net of cost) | Position | 7 | â |
| D1 | Stop Validity | Risk | 8 | 4H |
| D2 | Volatility (ATR) | Risk | 4 | 1D |
| D3 | Correlation | Risk | 3 | Portfolio |
| E1 | Funding Rate | Context | 2 | Live API |
| E2 | BTC Correlation | Context | 2 | â |
| E3 | Fear & Greed | Context | 1 | BTC proxy |

---

## Data Sources (v7.2)

- **Crypto**: Binance public API, 49 USDT pairs (dynamic discovery, top by volume)
- **Stocks**: Bybit public API, 49 US equity perpetuals (7 sectors)
- **News**: 6 RSS sources + Google Translate -> Top 10 impact
- **K-line limits**: 5M=1440, 15M=1344, 1H=1440, 4H=720, 1D=1095 bars
- **Cache**: 24h pickle cache, 7x speedup on repeat runs
