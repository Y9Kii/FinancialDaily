"""Trend-market scoring function library.

Each file contains one or more scoring functions for a specific indicator group.
All functions return (score: float, rationale: str).
"""
from .structure import _score_trend_structure
from .ema import _score_trend_ema
from .adx import _score_trend_adx
from .mtf import _score_trend_mtf_consistency
from .rsi import _score_momentum_rsi, _score_momentum_extreme
from .macd import _score_momentum_macd
from .volume import _score_momentum_volume
from .position import _score_position_sr, _score_position_distance, _score_position_rr_v81
from .wick import score_wick_quality
from .ema_bounce import score_ema_bounce

__all__ = [
    "_score_trend_structure", "_score_trend_ema", "_score_trend_adx",
    "_score_trend_mtf_consistency",
    "_score_momentum_rsi", "_score_momentum_extreme", "_score_momentum_macd",
    "_score_momentum_volume",
    "_score_position_sr", "_score_position_distance", "_score_position_rr_v81",
    "score_wick_quality", "score_ema_bounce",
]
