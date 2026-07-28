# Financial Daily -- Project Progress

> v10.0 | 2026-07-28 | Tier-weighted scoring (S/A/B/C/EX) + full indicator optimization

---

## Quick Recovery

```
Project:  C:\Users\14117\FinancialDaily
Python:   C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
Backend:  python -m uvicorn backend.main:app --host 0.0.0.0 --port 8765
Frontend: .\node_modules\.bin\vite.cmd --host 0.0.0.0 --port 5173 (from frontend/)
Generate: python run_v3_report_no_push.py
Open:     http://localhost:5173
```

---

## Completed (v7.0 - v7.2)

### v7.0: Modular Frontend
- [x] Sidebar navigation (SVG icons, collapsible, framer-motion)
- [x] 3 modules: Home / News / Opportunities
- [x] Shared layer: types, format, translate, components
- [x] Glass morphism CSS + grade animations (SSS rainbow, SS gold)
- [x] 4-column responsive grid

### v7.1: Scoring Engine
- [x] 17 indicators, 0-100 scale, 5 categories (35/25/20/15/5)
- [x] MTF weighting (1Dx1.5, 4Hx1.2, 1Hx1.0)
- [x] 16 trade type classification
- [x] Soft gate system (6 risk tags)
- [x] Trade logic / bear case / invalidation generation
- [x] 55 crypto + 49 stocks dynamic pool

### v7.2: Reliability + Infrastructure
- [x] **Market structure**: >=2 swing pairs, >=60% dominant ratio
- [x] **Regime detection**: trending/ranging/transitional per TF
- [x] **Ranging adjustment**: 2+ TFs -> position -60%
- [x] **Cost-adjusted R:R**: crypto 0.2%, stock 0.1%
- [x] **R:R hard penalty**: -10 pts below minimum
- [x] **RSI headwind**: -3 pts elevated RSI on longs
- [x] **Funding rate**: live Binance Futures API
- [x] **Portfolio risk**: concentration, correlation, exposure
- [x] **Backtest engine**: walk-forward + metrics
- [x] **Stress test**: 5 historical scenarios + gap risk
- [x] **24h OHLCV cache**: 7x speedup, auto-merge latest bars
- [x] **K-line limits**: 5M=1440, 15M=1344, 1H=1440, 4H=720, 1D=1095
- [x] **Parallel stock fetching**: ThreadPoolExecutor, 5x speedup
- [x] **Auto cache-bust**: fetch URL + timestamp + no-store headers
- [x] **Vite proxy**: Cache-Control headers on all API responses
- [x] **HTML export**: auto-save to reports/html/ on each run
- [x] **Report archive**: 4 JSON reports saved, never deleted
- [x] **Domain model**: CONTEXT.md + 4 ADRs in docs/adr/
- [x] **Architecture docs**: 10 documents in docs/architecture/

### v8.0: S/R Zone Redesign (multi-TF interaction-cycle tracking)
- [x] **Interaction-cycle tracking**: approach contact reaction respect, not bar overlap
- [x] **Break detection**: price traverses zone + next bar body outside = break
- [x] **Zone flipping**: broken support -> resistance, vice versa; zombie timeout
- [x] **Per-TF detection**: 1D/4H/1H independent zones + multi-TF alignment merging
- [x] **ATR-bounded zones**: width = ATR * multiplier (1.5x/1.2x/0.8x per TF)
- [x] C1/C2 scoring updated to zone-based (degradation curve, ATR distance)

### v8.1: Structural TP/SL/RR System
- [x] **Hard RR gate**: RR_TP2 < 1.5 -> skip symbol entirely
- [x] **SL 4-priority**: entry bar extreme > 1H swing > 4H swing > ATR fallback
- [x] **Three-segment TP**: TP1=1.5R fixed (35%), TP2=near structural (50%), TP3=far structural (15%)
- [x] **Symmetric SLxTP2 pairing**: both draw from multi-TF swing pool, pick best RR combo
- [x] **Position sizing**: wider stop -> smaller position (1.5 / SL_ATR_mult)
- [x] **Bar-window limits**: 1H=120, 4H=80, 1D=40 bars for swing candidates
- [x] **Penny stock filter**: price < \.01 skipped
- [x] **TP3 distance cap**: 5-8x ATR for far structural targets


### v9.1: Three-Layer Module Architecture
- [x] **Layer 1 (skeleton)**: backend/modules/ with frontend/
- [x] **Layer 2 (modules)**: opportunities/, home/, news/
- [x] **Layer 3 (scoring)**: opportunities/scoring/ (10 files) + indicators.py + sr_zones.py
- [x] Old backend/scoring/ and backend/analysis/ removed, all imports updated


### v9.0: Documentation Cleanup + Architecture Reorganization
- [x] **Removed stale docs**: 9 root MDs + 10 architecture docs + 3 superpowers (all v7.0 era)
- [x] **Retained**: PROGRESS.md, CONTEXT.md, README.md, 8 ADRs, 1 design spec
- [x] **OKX exclusive**: removed Binance + CoinGecko from multi-source chain
- [x] **ThreadPoolExecutor**: 5-worker parallel fetching for both crypto and stocks
- [x] **Scheduled task**: Windows daily task at 08:00 for auto report generation

### v10.0: Tier-Weighted Scoring (completed)

---

## v10.0: Tier-Weighted Scoring System (S/A/B/C/EX)

- [x] **Architecture restructure**: A-E category weights ¡ú S/A/B/C priority tiers (Ã—2.0/1.5/1.0/0.5)
- [x] **EX hard gates**: 5 red-flag conditions (RR/Vol/ADX/Funding/RSI), mark but don't eliminate
- [x] **Unbounded scoring**: removed 100-point cap, tier-weighted accumulation
- [x] **New indicators**: B5 Wick Quality (Pin Bar detection), B6 EMA Bounce (multi-EMA touch)
- [x] **Merged D1**: stop validity merged into R:R (S-tier)
- [x] **ADR-0006 override**: RR<1.5 no longer skips symbol, marks EX instead
- [x] **S-tier optimized**: A1(recency+ratio), A2(5-level+bonuses), A3(DI directional), C3(fixed gradient bug)
- [x] **A-tier optimized**: A4(TF-level weighted+ADX check), B2(divergence+resonance+4-tier), C1(width+alignment+strength)
- [x] **B-tier optimized**: B1(15m priority), B3(3-signal source), C2(side check), B5(full rewrite), B6(tolerance+EMA55)
- [x] **C-tier optimized**: B4(all symbols), D2(wider optimal zone), E1(4-tier), E2(BTC magnitude), E3(5-tier)
- [x] **EX optimized**: RR differentiated by trend mode, Vol by asset type, ADX tightened to <12/>70, new EXTREME_RSI
- [x] **46-symbol backtest**: score range 0-102.8, SSS=4, EX=15/46(33%)

### Pending: Architecture Split
- [ ] Split screener.py into scoring/ module (trend, momentum, position, sl_tp, rr_gate, orchestrator)
- [ ] Multi-window Codex development setup
- [ ] Direction detection repair for major coins
- [ ] Symbol pool cleanup


### v8.3: Structural Stop-Loss (P1 nearest effective level)
- [x] **P1: nearest structural level**: closest LH (short) or HL (long) swing point, not deepest trend start
- [x] **P1 mandatory**: no fallback to tight/non-structural P2-P4 stops
- [x] **RR gate only**: if P1 + best TP2 can't reach RR>=1.5, trade is rejected
- [x] **Multi-TF ATR**: per-timeframe ATR for distance filtering (1H=5x, 4H=8x)
- [x] **Per-TF scan**: bar-window limited swing detection per entry timeframe
- [x] **EMA alignment**: dynamic detection of which EMA market respects (21 vs 55) with touch-count decay

### v8.2: Multi-Source Data Layer
- [x] **OKX primary**: equal speed/accuracy to Binance, rarely blocked in China
- [x] **CoinGecko fallback**: prices + daily OHLCV, rate-limited but reliable
- [x] **Graceful degradation**: Binance unavailable -> OKX -> CoinGecko -> cached OHLCV
- [x] **Batch ticker optimization**: OKX single API call for all prices (volCcy24h sorting)
- [x] **24h change fix**: computed from open24h, not sodUtc8


---

## Pending

### P0: Score Accuracy (v8.0-v8.2 resolved)
- [x] S/R detection fix: interaction-cycle tracking, ATR-bounded zones, multi-TF fusion
- [x] Trade logic English cleanup: all entry/stop rationales in Chinese
- [x] Stop-loss: structural swing-based with symmetric SLxTP2 pairing

### P0: Resolved (v8.3)
- [x] P1 structural stop: nearest effective LH/HL level, mandatory, no fallback
- [x] TP2 structural targets: swing-based, symmetric SLxTP2 pairing
- [x] Hard RR gate: RR<1.5 -> skip trade

### P1: Next
- [ ] Direction detection for major stocks/coins (ETH, XRP, DOGE, AAPL, NVDA still NO_DIRECTION)
- [ ] Symbol pool cleanup (stablecoins, leveraged tokens in dynamic discovery)

### P1: Validation
- [ ] Backtest integration into daily report (C1/C2 returns "no data" for most)

### P1: Validation
- [ ] Backtest integration into daily report
- [ ] Weight validation via backtest
- [ ] Stress test integration

### P2: Completeness
- [ ] Stock symbol completion (26/49 fetched)
- [ ] Survivor bias (delisted coins)
- [ ] SSS threshold verification

---

## Architecture

```
backend/
  fetcher/      binance.py (55 crypto, dynamic + cached)
                bybit_stocks.py (49 stocks, cached + parallel)
  analysis/     indicators.py (16 functions)
                screener.py (17 indicators, v8.1 TP/SL/RR system)
                sr_zones.py (v8.0 interaction-cycle zones, multi-TF fusion)
  fetcher/
    sources/          okx.py, coingecko.py
    multi_crypto.py   multi-source orchestrator (OKX > Binance > CG)
  backtest/     engine.py, metrics.py, stress_test.py, runner.py
  api/          routes.py (FastAPI, auto-cache-bust)

frontend/src/
  App.tsx       Shell + fetch with cache-bust
  index.css     Dark + glass + grade animations
  shared/       types, format, translate, components
  modules/      home, news, opportunities

reports/
  4 date folders/   JSON reports (accumulated)
  html/                          Standalone HTML exports (timestamped)

docs/
  architecture/  10 docs (0-2 layer)
  adr/           4 ADRs
  PROGRESS.md    This file
  CONTEXT.md     Domain glossary v7.2
```

---

## Scoring Evolution

| Version | Core | Key Change |
|---------|------|-----------|
| v7.0 | Modular frontend | Sidebar + 3 modules |
| v7.1 | 17 indicators + MTF | 0-100 + 16 types + soft gates |
| **v7.2** | **Reliability** | **Structure fix + regime + costs + cache + export** |
| **v8.0** | **S/R zones** | **Interaction cycles + multi-TF fusion + zone flipping** |
| **v8.1** | **TP/SL/RR** | **Hard RR gate + 3-segment structural TP + symmetric pairing** |
| **v8.2** | **Multi-source** | **OKX primary + CoinGecko fallback + graceful degradation** |
| **v8.3** | **Structural stop** | **Nearest LH/HL level, P1 mandatory, no fallback** |

---

## Key Decisions (see docs/adr/)

1. ADR-0001: Dominant structure (>=2 pairs, >=60%)
2. ADR-0002: Per-timeframe regime detection
3. ADR-0003: Cost-adjusted R:R with hard penalty
4. ADR-0004: Soft gate system
