with open("backend/modules/opportunities/scoring/shared.py", "r", encoding="utf-8") as f:
    c = f.read()

trend_weights = """
# Trend market weights (Sx2.5, Ax2.5, Bx0.8, Cx0.4)
TREND_WEIGHTS = {"S": 2.5, "A": 2.5, "B": 0.8, "C": 0.4}
"""

c = c.replace(
    "# Tier weight multipliers (S/A/B/C)\nTIER = {",
    trend_weights + "\n# Tier weight multipliers (S/A/B/C)\nTIER = {"
)

with open("backend/modules/opportunities/scoring/shared.py", "w", encoding="utf-8", newline="") as f:
    f.write(c)
print("shared.py done")

# Update orchestrator.py to use weights based on market state
with open("backend/modules/opportunities/scoring/orchestrator.py", "r", encoding="utf-8") as f:
    c2 = f.read()

# Add TREND_WEIGHTS to import
c2 = c2.replace(
    "from backend.modules.opportunities.scoring.shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, INDICATOR_BUDGET, EX_CONDITIONS, _detail, _compute_final_grade, _detect_trade_type",
    "from backend.modules.opportunities.scoring.shared import Scorecard, TradeLevels, TradeTypeInfo, IndicatorDetail, TIER, TREND_WEIGHTS, INDICATOR_BUDGET, EX_CONDITIONS, _detail, _compute_final_grade, _detect_trade_type"
)

# Replace the entire scoring block. Find the start
old_start = "    # === SCORE ALL INDICATORS (budget-based) ==="
new_start = """    # === SCORE ALL INDICATORS (weight-based, trend-adaptive) ===
    # Use trend weights if market is trending (ADX >= 20), else default
    quad = env_state.get("quadrant", "")
    weights = TREND_WEIGHTS if "trend" in quad else TIER

    c.total = 0.0"""

c2 = c2.replace(old_start, new_start)

# Replace all INDICATOR_BUDGET-based lines with weight-based
replacements = {
    'c.total += (s_a1 / 12) * INDICATOR_BUDGET["A1_structure"]': 'c.total += s_a1 * weights["S"]',
    'c.total += (s_a2 / 10) * INDICATOR_BUDGET["A2_ema"]': 'c.total += s_a2 * weights["S"]',
    'c.total += (s_a3 / 8) * INDICATOR_BUDGET["A3_adx"]': 'c.total += s_a3 * weights["S"]',
    'c.total += (s_c3 / 7) * INDICATOR_BUDGET["C3_rr"]': 'c.total += s_c3 * weights["S"]',
    'c.total += (s_a4 / 5) * INDICATOR_BUDGET["A4_mtf"]': 'c.total += s_a4 * weights["A"]',
    'c.total += (s_b2 / 7) * INDICATOR_BUDGET["B2_extreme"]': 'c.total += s_b2 * weights["A"]',
    'c.total += (s_c1 / 8) * INDICATOR_BUDGET["C1_sr"]': 'c.total += s_c1 * weights["A"]',
    'c.total += (s_b1 / 8) * INDICATOR_BUDGET["B1_rsi_slope"]': 'c.total += s_b1 * weights["B"]',
    'c.total += (s_b3 / 6) * INDICATOR_BUDGET["B3_macd"]': 'c.total += s_b3 * weights["B"]',
    'c.total += (s_c2 / 5) * INDICATOR_BUDGET["C2_distance"]': 'c.total += s_c2 * weights["B"]',
    'c.total += (s_wick / 8) * INDICATOR_BUDGET["B5_wick"]': 'c.total += s_wick * weights["B"]',
    'c.total += (s_ema_b / 8) * INDICATOR_BUDGET["B6_ema"]': 'c.total += s_ema_b * weights["B"]',
    'c.total += (s_b4 / 4) * INDICATOR_BUDGET["B4_volume"]': 'c.total += s_b4 * weights["C"]',
    'c.total += (s_d2 / 4) * INDICATOR_BUDGET["D2_vol"]': 'c.total += s_d2 * weights["C"]',
    'c.total += (3 / 3) * INDICATOR_BUDGET["D3_corr"]': 'c.total += 3 * weights["C"]',
    'c.total += (s_e1 / 2) * INDICATOR_BUDGET["E1_funding"]': 'c.total += s_e1 * weights["C"]',
    'c.total += (s_e2 / 2) * INDICATOR_BUDGET["E2_btc"]': 'c.total += s_e2 * weights["C"]',
    'c.total += (s_e3 / 1) * INDICATOR_BUDGET["E3_fg"]': 'c.total += s_e3 * weights["C"]',
}

for old, new in replacements.items():
    c2 = c2.replace(old, new)

# Update section headers
c2 = c2.replace("# S-tier (80 pts budget)", "# S-tier (x2.5 trend)")
c2 = c2.replace("# A-tier (40 pts budget)", "# A-tier (x2.5 trend)")
c2 = c2.replace("# B-tier (30 pts budget)", "# B-tier (x0.8 trend)")
c2 = c2.replace("# C-tier (20 pts budget)", "# C-tier (x0.4 trend)")

with open("backend/modules/opportunities/scoring/orchestrator.py", "w", encoding="utf-8", newline="") as f:
    f.write(c2)
print("orchestrator.py done")
