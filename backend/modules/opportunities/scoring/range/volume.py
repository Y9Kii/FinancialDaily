"""Trend-market scoring ? see scoring/trend/__init__.py for exports."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail
from backend.modules.opportunities.indicators import calc_rsi, calc_ema, calc_macd, detect_divergence, check_volume_confirmation, mtf_weight, calc_rsi_slope, calc_adx

def _score_momentum_volume(df_1d, symbol, direction):
    """B4: Volume confirmation (0-4) — all coins, granular tiers."""
    if df_1d is None or "volume" not in df_1d.columns or len(df_1d) < 23:
        return 2, "无成交量数据"
    avg = float(df_1d["volume"].rolling(20).mean().iloc[-1])
    last = float(df_1d["volume"].iloc[-1])
    ratio = last / avg if avg > 0 else 1
    bullish = float(df_1d["close"].iloc[-1]) > float(df_1d["open"].iloc[-1])
    aligned = (direction == "long" and bullish) or (direction == "short" and not bullish)

    if ratio >= 2.0 and aligned:
        s = 4
    elif ratio >= 1.5 and aligned:
        s = 3.5
    elif ratio >= 1.2 and aligned:
        s = 3
    elif aligned:
        s = 2.5
    elif ratio >= 1.5 and not aligned:
        s = 1
    elif not aligned:
        s = 1.5
    else:
        s = 2
    return s, f"量比{ratio:.1f}x 方向{'一致' if aligned else '背离'}"

