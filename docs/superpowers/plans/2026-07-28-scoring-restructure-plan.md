# Scoring System Priority-Tier Restructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restructure scoring from 5-category (A-E) capped-100 to 5-tier (S/A/B/C/EX) weight-multiplier system with unbounded totals.

**Architecture:** Replace `CAT` weight dictionary with `TIER` multiplier dictionary in `shared.py`. Restructure `orchestrator.py` to accumulate scores via tier-weighted sum instead of category-capped sum. Add two new B-tier indicators (wick quality, EMA bounce). Add EX gate checks as red-flag tags (not elimination). Level thresholds map from raw tier-weighted totals.

**Tech Stack:** Python 3.12, pandas, NumPy. Existing `backend/modules/opportunities/scoring/` module structure preserved.

## Global Constraints

- All changes target `backend/modules/opportunities/scoring/` (canonical path per PATH_UPDATE.md)
- Do NOT touch `backend/scoring/` or `backend/analysis/` (stale copies)
- Do NOT modify individual indicator scoring logic (trend.py, momentum.py, position.py, risk.py, context.py, sl_tp.py, narratives.py) — only reclassify and re-weight
- S-tier: x2.0 | A-tier: x1.5 | B-tier: x1.0 | C-tier: x0.5
- EX conditions: RR<1.5, ATR%>7%, abs(funding)>0.1%, ADX<15 or >60 — mark red, do NOT skip
- Scorecard.ex_tags (new field) is separate from risk_tags
- Level thresholds: >=180 SSS, >=140 SS, >=100 S, >=60 A, >=20 B, else C

---

### Task 1: Update shared.py — Tier system, Scorecard, and EX enum

**Files:**
- Modify: `backend/modules/opportunities/scoring/shared.py`

**Interfaces:**
- Produces: `TIER` dict, `EX_TAGS` enum/list, updated `Scorecard` with `ex_tags: list[str]`, updated `_compute_final_grade` with tier-based thresholds

- [ ] **Step 1: Replace CAT with TIER and define EX enum**

In `shared.py`, replace the `CAT` / `TOTAL` block with:

```python
# Tier weight multipliers (S/A/B/C)
TIER = {
    "S": 2.0,
    "A": 1.5,
    "B": 1.0,
    "C": 0.5,
}

# EX hard-gate triggers (mark red, do not eliminate)
EX_CONDITIONS = {
    "RR_INSUFFICIENT": "R:R(TP2) < 1.5",
    "EXTREME_VOLATILITY": "ATR% > 7%",
    "EXTREME_FUNDING": "abs(funding) > 0.1%",
    "EXTREME_ADX": "ADX < 15 or > 60",
}
```

- [ ] **Step 2: Add ex_tags field to Scorecard**

In the `Scorecard` dataclass, add:

```python
ex_tags: list[str] = field(default_factory=list)
```

right after the existing `risk_tags` field.

- [ ] **Step 3: Update _compute_final_grade with tier-based thresholds**

Replace the `_compute_final_grade` function body with tier-threshold mapping:

```python
def _compute_final_grade(total_score):
    """Map tier-weighted total to grade. Unbounded input, threshold-based output."""
    if total_score >= 180:
        return "SSS"
    elif total_score >= 140:
        return "SS"
    elif total_score >= 100:
        return "S"
    elif total_score >= 60:
        return "A"
    elif total_score >= 20:
        return "B"
    else:
        return "C"
```

Note: signature changes from `(score, base_grade)` to `(total_score)` — the 16-type trade table no longer drives grade.

- [ ] **Step 4: Verify shared.py is importable**

Run:
```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "from backend.modules.opportunities.scoring.shared import TIER, EX_CONDITIONS, Scorecard, _compute_final_grade; print('TIER:', TIER); print('EX:', EX_CONDITIONS); print('Grade 150:', _compute_final_grade(150)); print('Grade 50:', _compute_final_grade(50))"
```

Expected: TIER dict printed, EX dict printed, grade "SS" for 150, grade "A" for 50.

- [ ] **Step 5: Commit**

```bash
git add backend/modules/opportunities/scoring/shared.py
git commit -m "feat: replace CAT weights with TIER multipliers, add EX enum and ex_tags to Scorecard"
```

---

### Task 2: Add wick quality indicator (B-tier, new)

**Files:**
- Create: `backend/modules/opportunities/scoring/wick_quality.py`

**Interfaces:**
- Produces: `score_wick_quality(ohlcv_data, direction, sr_result) -> (float, str)` — score 0-8, rationale

- [ ] **Step 1: Create the indicator module**

```python
"""Wick quality indicator — detects long wicks at key levels as entry buff."""
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import calc_atr


def score_wick_quality(ohlcv_data, direction, sr_result=None):
    """Score wick quality at/near key S/R zones (0-8, B-tier x1.0).
    
    Detects long lower (support) or upper (resistance) wicks
    that indicate price rejection at key levels — a high-quality
    entry confirmation signal.
    """
    df_1h = ohlcv_data.get("1h")
    df_15m = ohlcv_data.get("15m")
    
    if df_1h is None or len(df_1h) < 20:
        return 0, "insufficient 1H data"
    
    # Compute bar properties for 1H
    body = abs(df_1h["close"] - df_1h["open"])
    total_range = df_1h["high"] - df_1h["low"]
    total_range = total_range.replace(0, np.nan)
    
    if direction == "long":
        lower_wick = df_1h["low"].combine(df_1h[["open", "close"]].min(axis=1),
                                          lambda lo, ref: ref - lo)
        wick_ratio = lower_wick / total_range
    else:
        upper_wick = df_1h[["open", "close"]].max(axis=1).combine(df_1h["high"],
                                          lambda ref, hi: hi - ref)
        wick_ratio = upper_wick / total_range
    
    wick_ratio = wick_ratio.fillna(0)
    
    # Check last 3 bars for significant wicks (>= 60% of range)
    recent_wicks = wick_ratio.iloc[-3:]
    significant = recent_wicks[recent_wicks >= 0.6]
    
    if len(significant) == 0:
        # Also check 15m for micro-timing wicks
        if df_15m is not None and len(df_15m) >= 10:
            body_15m = abs(df_15m["close"] - df_15m["open"])
            range_15m = df_15m["high"] - df_15m["low"]
            range_15m = range_15m.replace(0, np.nan)
            
            if direction == "long":
                lower_w15 = df_15m["low"].combine(df_15m[["open", "close"]].min(axis=1),
                                                   lambda lo, ref: ref - lo)
                wick_ratio_15 = (lower_w15 / range_15m).fillna(0)
            else:
                upper_w15 = df_15m[["open", "close"]].max(axis=1).combine(df_15m["high"],
                                                   lambda ref, hi: hi - ref)
                wick_ratio_15 = (upper_w15 / range_15m).fillna(0)
            
            recent_15 = wick_ratio_15.iloc[-5:]
            sig_15 = recent_15[recent_15 >= 0.6]
            
            if len(sig_15) > 0:
                return 3, f"15m long {'lower' if direction == 'long' else 'upper'} wick {sig_15.iloc[-1]:.0%}, entry signal"
        
        return 1, "no significant wick in recent 3 1H bars"
    
    best_wick = significant.iloc[-1]
    
    # Bonus: wick at S/R zone
    zone_bonus = 0
    if sr_result:
        zone = sr_result.get("nearest_support") if direction == "long" else sr_result.get("nearest_resistance")
        if zone is not None:
            last_low = float(df_1h["low"].iloc[-1])
            if direction == "long" and abs(last_low - zone.lower) / max(zone.atr_val, 0.0001) <= 1.0:
                zone_bonus = 3
            elif direction == "short":
                last_high = float(df_1h["high"].iloc[-1])
                if abs(last_high - zone.upper) / max(zone.atr_val, 0.0001) <= 1.0:
                    zone_bonus = 3
    
    # Score based on wick strength and count
    if len(significant) >= 2:
        base = 5
        desc = f"consecutive {len(significant)} long {'lower' if direction == 'long' else 'upper'} wicks"
    else:
        base = 4
        best_pct = best_wick
        desc = f"long {'lower' if direction == 'long' else 'upper'} wick {best_pct:.0%}"
    
    total = min(8, base + zone_bonus)
    if zone_bonus > 0:
        desc += ", at S/R zone"
    
    return total, desc
```

- [ ] **Step 2: Verify import and basic call**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "from backend.modules.opportunities.scoring.wick_quality import score_wick_quality; print('Module loaded OK')"
```

- [ ] **Step 3: Commit**

```bash
git add backend/modules/opportunities/scoring/wick_quality.py
git commit -m "feat: add wick quality indicator (B-tier, wick detection at key levels)"
```

---

### Task 3: Add EMA bounce confirmation indicator (B-tier, new)

**Files:**
- Create: `backend/modules/opportunities/scoring/ema_bounce.py`

**Interfaces:**
- Produces: `score_ema_bounce(ohlcv_data, direction, entry_price) -> (float, str)` — score 0-8, rationale

- [ ] **Step 1: Create the indicator module**

```python
"""EMA bounce confirmation — detects price respect of EMA21/55 on entry timeframe."""
import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import calc_ema


def score_ema_bounce(ohlcv_data, direction, entry_price):
    """Score EMA bounce quality on entry timeframes (0-8, B-tier x1.0).
    
    Checks whether price has bounced off EMA21 or EMA55 as support (long)
    or resistance (short) in recent bars. The bounce pattern confirms the
    EMA as a validated level that the market respects.
    """
    df_1h = ohlcv_data.get("1h")
    df_15m = ohlcv_data.get("15m")
    
    if df_1h is None or len(df_1h) < 55:
        return 0, "insufficient 1H data for EMA calculation"
    
    score = 0
    reasons = []
    
    # Check 1H EMA bounces
    for period, label, max_bonus in [(21, "EMA21", 4), (55, "EMA55", 3)]:
        if len(df_1h) < period + 5:
            continue
        ema_vals = calc_ema(df_1h, period)
        
        # Look at last 10 bars for EMA touch-and-bounce patterns
        touches = 0
        for i in range(max(0, len(df_1h) - 10), len(df_1h) - 1):
            bar_low = float(df_1h["low"].iloc[i])
            bar_high = float(df_1h["high"].iloc[i])
            bar_close = float(df_1h["close"].iloc[i])
            ema = float(ema_vals.iloc[i])
            
            if direction == "long":
                # Support: low touches EMA then close above it
                if bar_low <= ema * 1.003 and bar_close > ema:
                    touches += 1
            else:
                # Resistance: high touches EMA then close below it
                if bar_high >= ema * 0.997 and bar_close < ema:
                    touches += 1
        
        if touches >= 2:
            score += max_bonus
            reasons.append(f"1H {label} touched {touches}x then bounced")
        elif touches == 1:
            score += max_bonus // 2
            reasons.append(f"1H {label} touched 1x")
    
    # Check 15m EMA bounces for micro-timing bonus
    if df_15m is not None and len(df_15m) >= 55:
        ema21_15 = calc_ema(df_15m, 21)
        touches_15 = 0
        for i in range(max(0, len(df_15m) - 15), len(df_15m) - 1):
            bar_low = float(df_15m["low"].iloc[i])
            bar_high = float(df_15m["high"].iloc[i])
            bar_close = float(df_15m["close"].iloc[i])
            ema = float(ema21_15.iloc[i])
            
            if direction == "long":
                if bar_low <= ema * 1.002 and bar_close > ema:
                    touches_15 += 1
            else:
                if bar_high >= ema * 0.998 and bar_close < ema:
                    touches_15 += 1
        
        if touches_15 >= 2:
            score += 1
            reasons.append(f"15m EMA21 confirmed {touches_15}x")
    
    score = min(8, score)
    if score == 0:
        return 1, "no recent EMA bounce signal"
    
    return score, " | ".join(reasons)
```

- [ ] **Step 2: Verify import**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "from backend.modules.opportunities.scoring.ema_bounce import score_ema_bounce; print('Module loaded OK')"
```

- [ ] **Step 3: Commit**

```bash
git add backend/modules/opportunities/scoring/ema_bounce.py
git commit -m "feat: add EMA bounce confirmation indicator (B-tier, EMA21/55 respect)"
```

---

### Task 4: Restructure orchestrator.py — tier-weighted scoring and EX checks

**Files:**
- Modify: `backend/modules/opportunities/scoring/orchestrator.py`

**Interfaces:**
- Consumes: `TIER`, `EX_CONDITIONS`, `_compute_final_grade` (updated signature) from `shared.py`; `score_wick_quality` from `wick_quality.py`; `score_ema_bounce` from `ema_bounce.py`
- Produces: unchanged `score_symbol()` and `run_screening()` signatures, but Scorecard now has `ex_tags` and tier-weighted `total`

- [ ] **Step 1: Update imports at top of orchestrator.py**

First, add `calc_adx` to the indicators import (needed for raw ADX EX check):

In the existing `from backend.modules.opportunities.indicators import (...)` line, add `calc_adx` to the import list.

Then, replace the scoring module imports with updated list:

```python
from .shared import (
    Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail,
    TIER, EX_CONDITIONS, _detail, _compute_final_grade, _detect_trade_type
)
from .trend import _score_trend_structure, _score_trend_ema, _score_trend_adx, _score_trend_mtf_consistency
from .momentum import _score_momentum_rsi, _score_momentum_extreme, _score_momentum_macd, _score_momentum_volume
from .position import _score_position_sr, _score_position_distance, _score_position_rr_v81
from .risk import _score_risk_volatility, _score_risk_correlation
from .context import _score_context_funding, _score_context_btc, _score_context_fear_greed
from .narratives import _generate_trade_logic, _generate_bear_case, _generate_invalidation
from .wick_quality import score_wick_quality
from .ema_bounce import score_ema_bounce
```

Note: removed `_score_risk_stop` (D1 — merged into RR), `_clean_rationale`, `_extract_number` (now in shared.py).

- [ ] **Step 2: Remove hard RR-gate elimination (ADR-0006 override)**

Find the block:
```python
if best_sl is None:
    c.direction = "wait"
    c.risk_tags.append("POOR_RR")
    c.total = 0
    return c
```
Replace with:
```python
if best_sl is None:
    # No viable structural stop found — keep in results with EX tag
    c.ex_tags.append("RR_INSUFFICIENT")
    tl.stop_loss = round(c.price * 0.95, 4) if direction == "long" else round(c.price * 1.05, 4)
    tl.rr_tp2 = 0
```

Find the second elimination block:
```python
if best_rr < 1.5:
    c.direction = "wait"
    c.risk_tags.append("POOR_RR")
    c.total = 0
    return c
    return c
```
Replace with:
```python
if best_rr < 1.5:
    c.ex_tags.append("RR_INSUFFICIENT")
```

(The stray duplicate `return c` is also removed.)

Find the first structural-SL fallback (around the `if structural_sl:` block). Ensure when no structural SL found, the code falls through to the fallback logic. Replace the `if best_sl is None: c.direction = "wait"` guard that returned early.

- [ ] **Step 3: Replace total score calculation block**

Find the indicator scoring section (starting around `# ---- SCORE ALL INDICATORS ----`). Replace the entire scoring block with tier-weighted accumulation:

```python
    # ---- SCORE ALL INDICATORS (tier-weighted) ----
    tier_scores = {"S": 0.0, "A": 0.0, "B": 0.0, "C": 0.0}

    # === S-tier (x2.0): Market structure, EMA, ADX, R:R ===
    s_a1, r_a1 = _score_trend_structure(df_1d, df_4h)
    c.details.append(_detail("A1_structure", "struct+EMA", "S", s_a1, 12, r_a1))
    tier_scores["S"] += s_a1 * TIER["S"]

    s_a2, r_a2 = _score_trend_ema(df_1d, df_4h)
    c.details.append(_detail("A2_ema", "EMA alignment", "S", s_a2, 10, r_a2))
    tier_scores["S"] += s_a2 * TIER["S"]

    s_a3, r_a3 = _score_trend_adx(df_1d)
    c.details.append(_detail("A3_adx", "ADX", "S", s_a3, 8, r_a3))
    tier_scores["S"] += s_a3 * TIER["S"]

    s_c3, r_c3 = _score_position_rr_v81(tl.rr_tp2)
    c.details.append(_detail("C3_rr", "R:R", "S", s_c3, 7, r_c3))
    tier_scores["S"] += s_c3 * TIER["S"]

    # === A-tier (x1.5): MTF consistency, RSI extreme, S/R quality ===
    s_a4, r_a4 = _score_trend_mtf_consistency(ohlcv_data, direction)
    c.details.append(_detail("A4_mtf", "MTF consistency", "A", s_a4, 5, r_a4))
    tier_scores["A"] += s_a4 * TIER["A"]

    s_b2, r_b2 = _score_momentum_extreme(ohlcv_data, direction)
    c.details.append(_detail("B2_extreme", "RSI extreme", "A", s_b2, 7, r_b2))
    tier_scores["A"] += s_b2 * TIER["A"]

    s_c1, r_c1 = _score_position_sr(sr_result, c.price, direction)
    c.details.append(_detail("C1_sr", "S/R quality", "A", s_c1, 8, r_c1))
    tier_scores["A"] += s_c1 * TIER["A"]

    # === B-tier (x1.0): RSI slope, MACD, S/R distance, wick, EMA bounce ===
    s_b1, r_b1 = _score_momentum_rsi(ohlcv_data, direction)
    c.details.append(_detail("B1_rsi_slope", "RSI slope", "B", s_b1, 8, r_b1))
    tier_scores["B"] += s_b1 * TIER["B"]

    s_b3, r_b3 = _score_momentum_macd(ohlcv_data, direction)
    c.details.append(_detail("B3_macd", "MACD", "B", s_b3, 6, r_b3))
    tier_scores["B"] += s_b3 * TIER["B"]

    s_c2, r_c2 = _score_position_distance(sr_result, c.price, direction)
    c.details.append(_detail("C2_distance", "Distance to S/R", "B", s_c2, 5, r_c2))
    tier_scores["B"] += s_c2 * TIER["B"]

    s_wick, r_wick = score_wick_quality(ohlcv_data, direction, sr_result)
    c.details.append(_detail("B5_wick", "Wick quality", "B", s_wick, 8, r_wick))
    tier_scores["B"] += s_wick * TIER["B"]

    s_ema_b, r_ema_b = score_ema_bounce(ohlcv_data, direction, tl.entry_price)
    c.details.append(_detail("B6_ema", "EMA bounce", "B", s_ema_b, 8, r_ema_b))
    tier_scores["B"] += s_ema_b * TIER["B"]

    # === C-tier (x0.5): Volume, volatility, correlation, funding, BTC, FG ===
    s_b4, r_b4 = _score_momentum_volume(df_1d, symbol, direction)
    c.details.append(_detail("B4_volume", "Volume", "C", s_b4, 4, r_b4))
    tier_scores["C"] += s_b4 * TIER["C"]

    s_d2, r_d2 = _score_risk_volatility(atr_pct)
    c.details.append(_detail("D2_vol", "Volatility", "C", s_d2, 4, r_d2))
    tier_scores["C"] += s_d2 * TIER["C"]

    # Simplified correlation
    c.details.append(_detail("D3_corr", "Correlation", "C", 3, 3, "OK (simplified)"))
    tier_scores["C"] += 3 * TIER["C"]

    # Funding rate
    funding_rate = None
    if c.asset_type == "crypto":
        try:
            import urllib.request, json
            pair = c.symbol + "USDT"
            url = f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={pair}"
            data = json.loads(urllib.request.urlopen(url, timeout=3).read())
            funding_rate = float(data.get("lastFundingRate", 0))
        except:
            pass
    s_e1, r_e1 = _score_context_funding(funding_rate)
    c.details.append(_detail("E1_funding", "Funding rate", "C", s_e1, 2, r_e1))
    tier_scores["C"] += s_e1 * TIER["C"]

    s_e2, r_e2 = _score_context_btc(btc_change, direction)
    c.details.append(_detail("E2_btc", "BTC correlation", "C", s_e2, 2, r_e2))
    tier_scores["C"] += s_e2 * TIER["C"]

    s_e3, r_e3 = _score_context_fear_greed(fg)
    c.details.append(_detail("E3_fg", "Fear & Greed", "C", s_e3, 1, r_e3))
    tier_scores["C"] += s_e3 * TIER["C"]

    # Compute tier-weighted total (unbounded)
    c.total = round(sum(tier_scores.values()), 1)
```

- [ ] **Step 4: Compute raw ADX and add EX checks**

Before the EX check block, compute the raw ADX value:

```python
    # Raw ADX for EX gate (need actual value, not scored 0-8)
    raw_adx = 0
    if df_1d is not None and len(df_1d) >= 30:
        raw_adx = float(calc_adx(df_1d).iloc[-1])
```

Then, add EX checks after the total calculation:

```python
    # === EX Hard Gates (red flag, no elimination) ===
    if tl.rr_tp2 < 1.5:
        c.ex_tags.append("RR_INSUFFICIENT")
    if atr_pct > 7:
        c.ex_tags.append("EXTREME_VOLATILITY")
    if funding_rate and abs(funding_rate) > 0.001:
        c.ex_tags.append("EXTREME_FUNDING")
    if raw_adx > 0 and (raw_adx < 15 or raw_adx > 60):
        c.ex_tags.append("EXTREME_ADX")
```

Replace the old grade logic:
```python
    # ---- Final grade (tier-based threshold) ----
    c.trade_type.risk_grade = _compute_final_grade(c.total)
```

Remove or comment out:
```python
    # trend_coef = {...}
    # tc = trend_coef.get(...)
    # c.total = round(c.total_raw * tc * tt.entry_coefficient, 1)
    # base_grade = tt.risk_grade
    # tt.risk_grade = _compute_final_grade(c.total, base_grade)
```

- [ ] **Step 5: Remove stale references**

Remove `_score_risk_stop` call (D1 — was scoring stop validity, now merged into RR logic). Remove `rsi_headwind_penalty` logic (B2b — no longer a separate penalty, B2_extreme is just an A-tier normal scorer). Remove `c.total_raw` references.

Keep the `check_portfolio_risk` function as-is — it's portfolio-level, not indicator-level.

- [ ] **Step 6: Verify orchestrator import**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "from backend.modules.opportunities.scoring.orchestrator import score_symbol, run_screening; print('Orchestrator loaded OK')"
```

- [ ] **Step 7: Dry-run with a small test**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "
from backend.modules.opportunities.scoring.shared import Scorecard
c = Scorecard(symbol='TEST', asset_type='crypto')
c.total = 150
from backend.modules.opportunities.scoring.shared import _compute_final_grade
print('Grade:', _compute_final_grade(c.total))
print('EX tags:', c.ex_tags)
print('OK')
"
```

Expected: `Grade: SS`, `EX tags: []`, `OK`.

- [ ] **Step 8: Run actual screening to verify no crashes**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "
from backend.modules.opportunities.scoring import run_screening
# Minimal smoke test — just verify import chain works
print('run_screening loaded successfully')
"
```

- [ ] **Step 9: Commit**

```bash
git add backend/modules/opportunities/scoring/orchestrator.py
git commit -m "feat: restructure scoring to tier-weighted system (S/A/B/C/EX), remove hard RR gate"
```

---

### Task 5: Update __init__.py exports

**Files:**
- Modify: `backend/modules/opportunities/scoring/__init__.py`

- [ ] **Step 1: Add new exports**

```python
"""Scoring engine modules."""
from .shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, EX_CONDITIONS
from .orchestrator import score_symbol, run_screening
from .wick_quality import score_wick_quality
from .ema_bounce import score_ema_bounce
```

- [ ] **Step 2: Verify full import chain**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "
from backend.modules.opportunities.scoring import (
    Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail,
    TIER, EX_CONDITIONS, score_symbol, run_screening,
    score_wick_quality, score_ema_bounce
)
print('All imports OK')
print('TIER:', TIER)
print('EX:', list(EX_CONDITIONS.keys()))
"
```

- [ ] **Step 3: Commit**

```bash
git add backend/modules/opportunities/scoring/__init__.py
git commit -m "feat: export new TIER, EX_CONDITIONS, wick and EMA bounce from scoring package"
```

---

### Task 6: Full integration test — run daily report generation

**Files:**
- No code changes — verification only

- [ ] **Step 1: Generate a test report**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" run_v3_report_no_push.py
```

- [ ] **Step 2: Check output for key signals**

Verify that:
- Report generates without errors
- Scored picks have tier-weighted totals (typically > 100 for good picks, not capped at 100)
- Grade labels appear (SSS/SS/S/A/B/C instead of the old system)
- EX-tagged picks still appear in results
- No `NO_DIRECTION` or `POOR_RR` eliminations — these now appear as low-score entries with EX tags

- [ ] **Step 3: Inspect a sample Scorecard**

```powershell
cd C:\Users\14117\FinancialDaily
& "C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -c "
import json, glob, os
reports = sorted(glob.glob('reports/*/report_*.json'), reverse=True)
if reports:
    with open(reports[0]) as f:
        data = json.load(f)
    picks = data.get('picks', data.get('results', []))
    print(f'Total picks: {len(picks)}')
    for p in picks[:3]:
        print(f\"  {p.get('symbol')}: total={p.get('total')}, grade={p.get('trade_type', {}).get('risk_grade', '?')}, ex_tags={p.get('ex_tags', [])}\")
"
```

- [ ] **Step 4: Note threshold calibration needs**

After inspection, note the actual score distribution. The thresholds (180/140/100/60/20) may need adjusting based on real data. Document findings for follow-up calibration.
