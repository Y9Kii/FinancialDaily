# Financial Daily -- Project Progress

> v10.4 | 2026-08-04 | 趋势/震荡双池拆分；2026-12-02 完成目录整理与文档校准

---

## Quick Recovery

```
Project:  C:\Users\14117\Desktop\FinancialDaily
Python:   C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
Backend:  python -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
Frontend: .\node_modules\.bin\vite.cmd --host 127.0.0.1 --port 5300  (from frontend/)
Generate: python run_daily_report.py
Smoke:    python scripts/smoke_test.py
Open:     http://localhost:5300
```

> 现行规范以 `README.md` / `AGENTS.md` / `docs/ARCHITECTURE.md` / `docs/DOMAIN.md` / `CHANGELOG.md` 为准。
> 本文件是 **v7–v10 的过程记录与待办**，保留历史原貌，不作为规范。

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

- [x] **Architecture restructure**: A-E 功能分类 → S/A/B/C 优先级分层（×2.0/1.5/1.0/0.5）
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



### v10.1: News Module Optimization (completed)
- [x] **Pipeline reorder**: fetch -> classify -> rank -> translate (was: translate all -> rank)
- [x] **AI pipeline split**: classify_items (keyword, <0.1s) + translate_items (Zhipu GLM / Google)
- [x] **Zhipu GLM-4-Flash integration**: AI batch translation, auto-fallback to Google Translate
- [x] **API cache layer**: in-memory TTL cache (5min), force bypass parameter
- [x] **Performance**: 82s -> 18s (keyword) / 43s cold -> 2s cached (instant)
- [x] **Bug fix**: double translation in run_v3_report_no_push.py
- [x] **Bug fix**: stale import path in scheduler.py (fetcher.news -> modules.news)
- [x] **Frontend rebuild**: dist/ synced with latest UI components
- [x] **Tests**: 7/7 passing

### v10.1: Frontend UI Redesign (completed 2026-07-29)
- [x] **PickCard rewrite**: EX red badge next to grade, risk_tags yellow/orange collapsible secondary
- [x] **TPBar component**: three-segment take-profit progress bar (TP1/TP2/TP3), card + modal shared
- [x] **DetailModal 3 tabs**: trade plan (TPBar), analysis logic (S/A/B/C tier flat layout), score details (sorted by completion %)
- [x] **IndicatorRow upgrade**: tier badge colors (S=purple, A=blue, B=green, C=gray), progress by score/max_score
- [x] **Score gradient**: rarity-based 0-170 (SSS rainbow, SS gold, S dark-gold, A green, B amber, C gray)
- [x] **Chinese full coverage**: all indicator labels, risk_tags, ex_tags, rationales translated to Chinese
- [x] **Format.ts expanded**: EX_TAG_CN, CATEGORY_CN, INDICATOR_LABEL_CN, INDICATOR_META fallback, resolveIndicatorMeta(), scoreGradient()
- [x] **Types updated**: PickItem.ex_tags, IndicatorDetail.category/max_score, TradeLevels.partial_tp2_ratio
- [x] **TradePanel simplified**: delegates to TPBar for backward compatibility
- [x] **CSS additions**: ex-badge, tag-ex, tag-risk, tp-bar-* full style set
- [x] **Backward compatible**: resolveIndicatorMeta() falls back to hardcoded INDICATOR_META when backend lacks category/max_score fields
- [x] **TypeScript**: zero compilation errors
### v10.3: Speed + Scoring Overhaul (completed 2026-08-04)

#### Speed Optimization
- [x] **Parallel scoring**: ThreadPoolExecutor(5) in run_screening, scoring 59s -> 37s
- [x] **Pre-fetch cache warming**: prefetch.py runs at 20:00 + system startup
- [x] **Scheduled tasks**: FinancialDaily-Prefetch at 20:00, FinancialDaily-Startup at login
- [x] **Startup script**: start_daily.bat auto-installs deps + starts servers

#### Scoring Engine v10.3
- [x] **Weight-based scoring**: Sx2.5, Ax2.0, Bx1.0, Cx0.5 (replaced budget-based)
- [x] **Unified market state**: detect_market_state() 5-dimension diagnosis (direction+trend+volatility+limit+confidence)
- [x] **Direction detection**: detect_direction() 3-signal voting (breakout+trend+structure), NO_DIRECTION 33% -> 0%
- [x] **Multi-TF market state**: 5 timeframes (1D/4H/1H/15M/5M), 1D priority x0.7 on conflict
- [x] **Adaptive RSI thresholds**: 5-tier per volatility regime, based on 104-sample OKX backtest
- [x] **Trade type simplification**: direct market_state.direction comparison, no redundant structure/EMA calls
- [x] **Tier adjustments**: B6 EMA bounce B->A, B4 Volume C->B, B2 RSI extreme A->B, B3 MACD B->C
- [x] **Grade thresholds**: SSS>=117, SS>=113, S>=106, A>=90, B>=60, C<60 (47-symbol distribution)
- [x] **New functions**: detect_market_state(), detect_direction(), atr_percentile(), rsi_thresholds()
- [x] **Backtest verified**: 47 symbols, NO_DIRECTION=0, score range 47-117


### v10.2: Budget-Based Scoring + RR Fix + Grade Calibration + Chinese Rationales (completed 2026-07-29)
- [x] **Budget-based scoring**: replaced tier weight multipliers with fixed budget allocation (S=80, A=40, B=30, C=20, total=170)
- [x] **Per-indicator budget**: 18 indicators each get fixed point cap = tier_budget x priority_pct
- [x] **7-trader analysis**: budget ratios derived from Paul Tudor Jones, Ed Seykota, Druckenmiller, Raschke, Minervini + 2 Chinese community archetypes
- [x] **A/B inversion fixed**: A-tier 18% > B-tier 14% (was 14.8% < 17.6% with weight multipliers)
- [x] **RR recalculation fix**: fallback stop now recalculates rr_tp2 from actual partial_tp2, fixing 11 symbols with C3_rr=0
- [x] **Grade thresholds calibrated**: SSS>=118, SS>=110, S>=102, A>=90, B>=60 (was 90/75/60/40/20, caused 50% SSS)
- [x] **Grade distribution**: SSS=5(11%), SS=6(13%), S=6(13%), A=7(15%), B=2(4%), wait=20(43%)
- [x] **Chinese rationales**: context.py, risk.py, wick_quality.py, ema_bounce.py, momentum.py fully translated; trend.py partial
- [x] **EX conditions**: RR differentiated by trend_mode (1.2-2.5), Vol by asset (crypto>10%, stock>7%), ADX tightened to <12/>70, new EXTREME_RSI
- [x] **Frontend UI v10.1**: PickCard EX badge, TPBar 3-segment, DetailModal 3 tabs, IndicatorRow tier colors, score gradient 0-170
- [x] **Frontend API doc**: docs/scoring-v10-frontend-api.md for frontend team

### Pending (v10.3 backlog)
- [ ] Ranging market scoring weights (mean reversion strategy)
- [ ] Adaptive entry timing (RSI/EMA thresholds follow volatility)
- [ ] Adaptive SL/TP (P1+ATR hybrid, TP ratio dynamic)
- [ ] Symbol pool cleanup (stablecoins, leveraged tokens)
- [ ] Home module backend implementation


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
  modules/
    opportunities/     scoring/ (12 files, tier-weighted S/A/B/C system)
                       indicators.py (16 technical indicators)
                       sr_zones.py (interaction-cycle zones, multi-TF fusion)
    news/              fetcher.py, ai_pipeline.py, cache.py (Zhipu GLM + TTL)
    home/              (empty, pending)
  fetcher/
    multi_crypto.py    OKX crypto data + ThreadPoolExecutor(5)
    bybit_stocks.py    Bybit stock data
    sources/okx.py     OKX klines + prices with local cache
  backtest/     engine.py, metrics.py, stress_test.py, runner.py
  modules/
    news/                ai_pipeline.py, cache.py, fetcher.py, ranker.py, etc.
  api/          routes.py (FastAPI, auto-cache-bust, news cache)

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
| **v10.0** | **Tier-weighted** | **S/A/B/C budget scoring (170pts), EX soft gates** |
| **v10.1** | **News + Frontend** | **AI pipeline, TTL cache, TPBar, DetailModal** |
| **v10.2** | **Budget scoring** | **Per-indicator budget, RR fix, Chinese rationales** |
| **v10.3** | **Speed** | **Parallel scoring, pre-fetch cache, startup script** |
| **v10.1** | **News optimization** | **AI pipeline + TTL cache + 4.5x speedup** |

---

## Key Decisions (see docs/adr/)

1. ADR-0001: Dominant structure (>=2 pairs, >=60%)
2. ADR-0002: Per-timeframe regime detection
3. ADR-0003: Cost-adjusted R:R with hard penalty
4. ADR-0004: Soft gate system
