"""Range-market scoring function library.

Each file contains range-specific scoring logic for an indicator group.
Mirrors scoring/trend/ structure — same filenames, range-adapted implementations.
"""
from .structure import _score_range_structure
from .ema import _score_trend_ema as _score_range_ema
from .adx import _score_range_adx
from .mtf import _score_trend_mtf_consistency as _score_range_mtf
from .rsi import _score_range_extreme, _score_range_rsi_slope
from .macd import _score_range_macd
from .volume import _score_momentum_volume as _score_range_volume
from .position import _score_position_sr as _score_range_sr
from .position import _score_range_distance
from .position import _score_position_rr_v81 as _score_range_rr
from .wick import score_range_wick
from .ema_bounce import score_range_ema_bounce

__all__ = [
    "_score_range_structure", "_score_range_ema", "_score_range_adx",
    "_score_range_mtf",
    "_score_range_extreme", "_score_range_rsi_slope", "_score_range_macd",
    "_score_range_volume",
    "_score_range_sr", "_score_range_distance", "_score_range_rr",
    "score_range_wick", "score_range_ema_bounce",
]
