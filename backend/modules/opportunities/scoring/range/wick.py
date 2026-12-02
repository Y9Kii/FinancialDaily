"""Range-market wick scoring — pin bars at range boundaries are high-conviction.

Trend: wick at EMA = entry confirmation.
Range: wick at range boundary = reversal confirmation — much higher weight.

Currently mirrors trend logic as placeholder.
"""
import pandas as pd
import numpy as np

def score_range_wick(ohlcv_data, direction, sr_result=None):
    """Range-market wick: pin bars at range boundaries.
    Placeholder: mirrors score_wick_quality for now."""
    from backend.modules.opportunities.scoring.trend.wick import score_wick_quality
    return score_wick_quality(ohlcv_data, direction, sr_result)
