with open("backend/modules/opportunities/scoring/shared.py", "r", encoding="utf-8") as f:
    c = f.read()

# 1. Add detect_market_state to imports, remove detect_regime if only used here
c = c.replace(
    "from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, detect_swing_points, calc_atr, calc_rsi, calc_ema, calc_adx, detect_regime, check_mtf_consistency",
    "from backend.modules.opportunities.indicators import check_market_structure, check_ema_alignment, detect_swing_points, calc_atr, calc_rsi, calc_ema, calc_adx, detect_market_state, check_mtf_consistency"
)

# 2. Replace tf_trend helper
old_helper = """    def tf_trend(df):
        if df is None or len(df) < 55:
            return "neutral"
        struct = check_market_structure(df, lookback=5)
        ema = check_ema_alignment(df)
        if struct["direction"] == "bullish" or ema == "bullish":
            return "bullish"
        elif struct["direction"] == "bearish" or ema == "bearish":
            return "bearish"
        return "neutral"

    big_trend = tf_trend(df_1d)
    small_trend = tf_trend(df_1h)"""

new_helper = """    def tf_trend(df):
        if df is None or len(df) < 25:
            return "neutral"
        state = detect_market_state(df)
        return state["direction"]

    big_trend = tf_trend(df_1d)
    small_trend = tf_trend(df_1h)"""

c = c.replace(old_helper, new_helper)

# 3. Remove ranging_count position reduction
old_range = """    # Regime adjustment
    ranging_count = 0
    for tf_key in ["1d", "4h", "1h"]:
        df_tf = ohlcv_data.get(tf_key)
        if df_tf is not None and len(df_tf) >= 55:
            reg = detect_regime(df_tf)
            if reg.get("regime") == "ranging":
                ranging_count += 1
    
    key = (tt.trend_mode, tt.entry_mode)
    if key in table:
        tt.risk_grade, tt.position_pct, tt.rr_multiplier, tt.entry_coefficient = table[key]
        # Ranging position reduction
        if ranging_count >= 2:
            tt.position_pct = round(tt.position_pct * 0.4, 1)
        elif ranging_count == 1:
            tt.position_pct = round(tt.position_pct * 0.7, 1)"""

new_range = """    key = (tt.trend_mode, tt.entry_mode)
    if key in table:
        tt.risk_grade, tt.position_pct, tt.rr_multiplier, tt.entry_coefficient = table[key]"""

c = c.replace(old_range, new_range)

with open("backend/modules/opportunities/scoring/shared.py", "w", encoding="utf-8", newline="") as f:
    f.write(c)
print("shared.py updated")
