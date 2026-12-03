# -*- coding: utf-8 -*-
# 1. shared.py
with open("backend/modules/opportunities/scoring/shared.py", "r", encoding="utf-8") as f:
    c = f.read()

trend_weights = """

# Trend market tier weights (multiplier per indicator)
TREND_TIER_WEIGHTS = {
    "S": 2.5,
    "A": 2.0,
    "B": 1.0,
    "C": 0.5,
}

"""

c = c.replace(
    '# Tier weight multipliers (S/A/B/C)\nTIER = {\n    "S": 2.0,',
    trend_weights + '# Tier weight multipliers (S/A/B/C) - deprecated, kept for reference\nTIER = {\n    "S": 2.0,'
)

# Update grade thresholds
old_g = '    if total_score >= 118:\n        return "SSS"\n    elif total_score >= 110:\n        return "SS"\n    elif total_score >= 102:\n        return "S"\n    elif total_score >= 90:\n        return "A"\n    elif total_score >= 60:\n        return "B"\n    else:\n        return "C"'
new_g = '    if total_score >= 129:\n        return "SSS"\n    elif total_score >= 118:\n        return "SS"\n    elif total_score >= 113:\n        return "S"\n    elif total_score >= 95:\n        return "A"\n    elif total_score >= 60:\n        return "B"\n    else:\n        return "C"'
c = c.replace(old_g, new_g)

with open("backend/modules/opportunities/scoring/shared.py", "w", encoding="utf-8", newline="") as f:
    f.write(c)
print("shared.py done")

# 2. orchestrator.py
with open("backend/modules/opportunities/scoring/orchestrator.py", "r", encoding="utf-8") as f:
    c2 = f.read()

# Update import
c2 = c2.replace(
    "from backend.modules.opportunities.scoring.shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, INDICATOR_BUDGET, EX_CONDITIONS, _detail, _compute_final_grade, _detect_trade_type",
    "from backend.modules.opportunities.scoring.shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, TREND_TIER_WEIGHTS, EX_CONDITIONS, _detail, _compute_final_grade, _detect_trade_type"
)

# Replace scoring section header
c2 = c2.replace(
    '    # === SCORE ALL INDICATORS (budget-based) ===\n    # Formula: weighted = (score / max_raw) * indicator_budget\n    # Each indicator contributes 0 to its budget cap based on % of max scored\n    c.total = 0.0\n\n    # S-tier (80 pts budget)',
    '    # === SCORE ALL INDICATORS (weight-based) ===\n    # Formula: weighted = score * tier_weight\n    c.total = 0.0\n\n    # S-tier (x2.5)'
)

c2 = c2.replace("# A-tier (40 pts budget)", "# A-tier (x2.0)")
c2 = c2.replace("# B-tier (30 pts budget)", "# B-tier (x1.0)")
c2 = c2.replace("# C-tier (20 pts budget)", "# C-tier (x0.5)")

# Replace all budget lines with weight lines
reps = [
    ('c.total += (s_a1 / 12) * INDICATOR_BUDGET["A1_structure"]', 'c.total += s_a1 * TREND_TIER_WEIGHTS["S"]'),
    ('c.total += (s_a2 / 10) * INDICATOR_BUDGET["A2_ema"]', 'c.total += s_a2 * TREND_TIER_WEIGHTS["S"]'),
    ('c.total += (s_a3 / 8) * INDICATOR_BUDGET["A3_adx"]', 'c.total += s_a3 * TREND_TIER_WEIGHTS["S"]'),
    ('c.total += (s_c3 / 7) * INDICATOR_BUDGET["C3_rr"]', 'c.total += s_c3 * TREND_TIER_WEIGHTS["S"]'),
    ('c.total += (s_a4 / 5) * INDICATOR_BUDGET["A4_mtf"]', 'c.total += s_a4 * TREND_TIER_WEIGHTS["A"]'),
    ('c.total += (s_b2 / 7) * INDICATOR_BUDGET["B2_extreme"]', 'c.total += s_b2 * TREND_TIER_WEIGHTS["B"]'),
    ('c.total += (s_c1 / 8) * INDICATOR_BUDGET["C1_sr"]', 'c.total += s_c1 * TREND_TIER_WEIGHTS["A"]'),
    ('c.total += (s_b1 / 8) * INDICATOR_BUDGET["B1_rsi_slope"]', 'c.total += s_b1 * TREND_TIER_WEIGHTS["B"]'),
    ('c.total += (s_b3 / 6) * INDICATOR_BUDGET["B3_macd"]', 'c.total += s_b3 * TREND_TIER_WEIGHTS["C"]'),
    ('c.total += (s_c2 / 5) * INDICATOR_BUDGET["C2_distance"]', 'c.total += s_c2 * TREND_TIER_WEIGHTS["B"]'),
    ('c.total += (s_wick / 8) * INDICATOR_BUDGET["B5_wick"]', 'c.total += s_wick * TREND_TIER_WEIGHTS["B"]'),
    ('c.total += (s_ema_b / 8) * INDICATOR_BUDGET["B6_ema"]', 'c.total += s_ema_b * TREND_TIER_WEIGHTS["A"]'),
    ('c.total += (s_b4 / 4) * INDICATOR_BUDGET["B4_volume"]', 'c.total += s_b4 * TREND_TIER_WEIGHTS["B"]'),
    ('c.total += (s_d2 / 4) * INDICATOR_BUDGET["D2_vol"]', 'c.total += s_d2 * TREND_TIER_WEIGHTS["C"]'),
    ('c.total += (3 / 3) * INDICATOR_BUDGET["D3_corr"]', 'c.total += 3 * TREND_TIER_WEIGHTS["C"]'),
    ('c.total += (s_e1 / 2) * INDICATOR_BUDGET["E1_funding"]', 'c.total += s_e1 * TREND_TIER_WEIGHTS["C"]'),
    ('c.total += (s_e2 / 2) * INDICATOR_BUDGET["E2_btc"]', 'c.total += s_e2 * TREND_TIER_WEIGHTS["C"]'),
    ('c.total += (s_e3 / 1) * INDICATOR_BUDGET["E3_fg"]', 'c.total += s_e3 * TREND_TIER_WEIGHTS["C"]'),
]

for old, new in reps:
    if old in c2:
        c2 = c2.replace(old, new)
    else:
        print(f"MISS: {old[:60]}")

with open("backend/modules/opportunities/scoring/orchestrator.py", "w", encoding="utf-8", newline="") as f:
    f.write(c2)

# Verify replacements
import re
remaining = re.findall(r'INDICATOR_BUDGET', c2)
print(f"orchestrator.py done — INDICATOR_BUDGET refs remaining: {len(remaining)}")

# 3. __init__.py
with open("backend/modules/opportunities/scoring/__init__.py", "r", encoding="utf-8") as f:
    c3 = f.read()
c3 = c3.replace(
    "from .shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, INDICATOR_BUDGET, EX_CONDITIONS",
    "from .shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, INDICATOR_BUDGET, TREND_TIER_WEIGHTS, EX_CONDITIONS"
)
with open("backend/modules/opportunities/scoring/__init__.py", "w", encoding="utf-8", newline="") as f:
    f.write(c3)
print("__init__.py done")
