"""Multi-source crypto fetcher with automatic fallback.

Priority: OKX > Binance > CoinGecko > CoinMarketCap (OKX primary — equally fast, rarely blocked in CN)
For each call, tries sources in order and returns first successful result.
OHLCV data: Binance and OKX provide full intraday bars; CoinGecko only 1d.
Prices: all four sources provide current prices.
"""
import time, logging
import pandas as pd
from .sources.symbols import DEFAULT_CRYPTO_SYMBOLS

logger = logging.getLogger(__name__)

# Try imports - gracefully handle missing sources
SOURCES = []

try:
    from .sources.okx import (
        fetch_ohlcv as o_ohlcv,
        fetch_current_prices as o_prices,
        fetch_all_data_cached as o_all,
        discover_symbols as o_discover,
    )
    SOURCES.append(("okx", o_ohlcv, o_prices, o_all, None))
except Exception:
    pass

def _try_source(method_idx: int, *args, **kwargs):
    """Try each source's method in priority order, return first successful result."""
    for i, source in enumerate(SOURCES):
        name = source[0]
        method = source[method_idx]
        if method is None:
            continue
        try:
            result = method(*args, **kwargs)
            if result is not None and (not isinstance(result, dict) or len(result) > 0):
                if i > 0:  # only log when fallback was used
                    print(f"  [OK] Data from {name}")
                return result
        except Exception as e:
            if i == 0:
                print(f"  [FAIL] {name}: {type(e).__name__}")
            continue
    return None if method_idx != 4 else DEFAULT_CRYPTO_SYMBOLS

def fetch_ohlcv(symbol: str, timeframe: str):
    return _try_source(1, symbol, timeframe) or pd.DataFrame()

def fetch_current_prices(symbols: list[str] | None = None):
    if symbols is None:
        symbols = _get_symbols()
    result = _try_source(2, symbols)
    return result if result else {}

def fetch_all_data(symbols: list[str], timeframes: list[str]):
    return _try_source(3, symbols, timeframes) or {}

def _get_symbols():
    """Get symbol list: try Binance dynamic, then OKX, then fallback."""
    for i, source in enumerate(SOURCES):
        name = source[0]
        disc = source[4]
        if disc is not None:
            try:
                symbols = list(disc.keys()) if isinstance(disc, dict) else disc
                if symbols and len(symbols) >= 20:
                    return symbols
            except Exception:
                continue
        # For OKX, try discovery function
        if name == "okx":
            try:
                from .sources.okx import discover_symbols as o_disc
                disc_map = o_disc()
                if disc_map and len(disc_map) >= 20:
                    return list(disc_map.keys())
            except Exception:
                continue
    return DEFAULT_CRYPTO_SYMBOLS

# Expose for backward compatibility
DYNAMIC_SYMBOL_MAP = None  # populated lazily

def get_dynamic_symbol_map():
    global DYNAMIC_SYMBOL_MAP
    if DYNAMIC_SYMBOL_MAP is None:
        for source in SOURCES:
            disc = source[4]
            if disc is not None:
                try:
                    symbols = list(disc.keys()) if isinstance(disc, dict) else disc
                    if symbols and len(symbols) >= 20:
                        DYNAMIC_SYMBOL_MAP = disc
                        return disc
                except Exception:
                    continue
        # Fallback
        DYNAMIC_SYMBOL_MAP = {s: s for s in DEFAULT_CRYPTO_SYMBOLS}
    return DYNAMIC_SYMBOL_MAP
