"""Range-market EMA bounce scoring — EMA as midline magnet (not trend support/resistance).

Trend: EMA bounces confirm trend direction.
Range: EMA acts as midline — price bounces from EMA toward range boundary.

Currently mirrors trend logic as placeholder.
"""

def score_range_ema_bounce(ohlcv_data, direction, entry_price):
    """Range-market EMA bounce: midline magnet bounce.
    Placeholder: mirrors score_ema_bounce for now."""
    from backend.modules.opportunities.scoring.trend.ema_bounce import score_ema_bounce
    return score_ema_bounce(ohlcv_data, direction, entry_price)
