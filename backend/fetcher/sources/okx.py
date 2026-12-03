"""OKX public API fetcher - spot market data, no auth required."""
import json, time, urllib.request
import pandas as pd
from .symbols import to_okx_instid, okx_to_internal, DEFAULT_CRYPTO_SYMBOLS

OKX_BASE = "https://www.okx.com/api/v5"
import os, pickle, hashlib
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parents[3] / "cache" / "ohlcv"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

def _cache_key(symbol, timeframe):
    return hashlib.md5(f"okx_{symbol}_{timeframe}".encode()).hexdigest()

def fetch_ohlcv_cached(symbol, timeframe):
    """Fetch OHLCV from OKX with local cache."""
    key = _cache_key(symbol, timeframe)
    cache_file = CACHE_DIR / f"{key}.pkl"

    if cache_file.exists():
        try:
            with open(cache_file, "rb") as f:
                cached = pickle.load(f)
            age_hours = (pd.Timestamp.now() - cached["cached_at"]).total_seconds() / 3600
            if age_hours < 72.0:
                cached["cached_at"] = pd.Timestamp.now()
                try:
                    with open(cache_file, "wb") as fw:
                        pickle.dump(cached, fw)
                except:
                    pass
                # Try merge fresh bars
                try:
                    fresh_df = fetch_ohlcv(symbol, timeframe)
                    if fresh_df is not None and len(fresh_df) > 0 and len(cached["df"]) > 0:
                        combined = pd.concat([cached["df"], fresh_df])
                        combined = combined[~combined.index.duplicated(keep="last")]
                        combined.sort_index(inplace=True)
                        return combined
                except Exception:
                    pass
                return cached["df"]
        except:
            pass

    df = fetch_ohlcv(symbol, timeframe)
    if df is not None and len(df) > 0:
        try:
            with open(cache_file, "wb") as f:
                pickle.dump({"df": df, "cached_at": pd.Timestamp.now()}, f)
        except:
            pass
    return df if df is not None else pd.DataFrame()


def _fetch_one_symbol(sym, timeframes):
    """Fetch all timeframes for one symbol (worker for parallel execution)."""
    sd = {}
    for tf in timeframes:
        try:
            df = fetch_ohlcv_cached(sym, tf)
            if not df.empty:
                sd[tf] = df
        except Exception:
            pass
    return (sym, sd) if sd else None

def fetch_all_data_cached(symbols, timeframes):
    """Fetch OHLCV for all symbols with caching, using ThreadPoolExecutor (5 workers)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    all_data = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(_fetch_one_symbol, sym, timeframes): sym for sym in symbols}
        for future in as_completed(futures):
            result = future.result()
            if result:
                sym, sd = result
                all_data[sym] = sd
    return all_data

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# OKX bar interval mapping
BAR_MAP = {"5m": "5m", "15m": "15m", "1h": "1H", "4h": "4H", "1d": "1D"}
LIMIT_MAP = {"5m": 300, "15m": 300, "1h": 300, "4h": 300, "1d": 365}


def _api(url, retries=2):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read().decode())
                if data.get("code") == "0":
                    return data.get("data", [])
                return []
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1)
    return []


def fetch_ohlcv(symbol: str, timeframe: str):
    inst_id = to_okx_instid(symbol)
    bar = BAR_MAP.get(timeframe, "1H")
    limit = LIMIT_MAP.get(timeframe, 365)
    url = f"{OKX_BASE}/market/candles?instId={inst_id}&bar={bar}&limit={limit}"
    try:
        data = _api(url)
        if not data:
            return pd.DataFrame()
        # OKX returns: [ts, o, h, l, c, vol, volCcy, volCcyQuote, confirm]
        rows = []
        for row in data:
            rows.append({
                "timestamp": pd.to_datetime(int(row[0]), unit="ms"),
                "open": float(row[1]), "high": float(row[2]),
                "low": float(row[3]), "close": float(row[4]),
                "volume": float(row[5]),
            })
        df = pd.DataFrame(rows)
        df.set_index("timestamp", inplace=True)
        df.sort_index(inplace=True)
        return df
    except Exception:
        return pd.DataFrame()


def fetch_current_prices(symbols: list[str] | None = None):
    if symbols is None:
        symbols = DEFAULT_CRYPTO_SYMBOLS[:55]

    result = {}
    symbol_set = set(s.upper() for s in symbols)
    # Batch fetch all spot USDT tickers, then filter
    try:
        url = f"{OKX_BASE}/market/tickers?instType=SPOT"
        data = _api(url)
        for t in data:
            inst_id = t.get("instId", "")
            if inst_id.endswith("-USDT"):
                sym = okx_to_internal(inst_id)
                if sym in symbol_set:
                    result[sym] = {
                        "price": float(t.get("last", 0)),
                        "change_24h": round((float(t.get("last",0))-float(t.get("open24h",0)))/max(float(t.get("open24h",1)),0.01)*100, 2),
                    }
    except Exception:
        # Fallback: per-symbol fetch
        for sym in symbols:
            try:
                inst_id = to_okx_instid(sym)
                url = f"{OKX_BASE}/market/ticker?instId={inst_id}"
                data = _api(url)
                if data:
                    t = data[0]
                    result[sym] = {
                        "price": float(t.get("last", 0)),
                        "change_24h": round((float(t.get("last",0))-float(t.get("open24h",0)))/max(float(t.get("open24h",1)),0.01)*100, 2),
                    }
            except Exception:
                continue
    return result


def fetch_all_data(symbols: list[str], timeframes: list[str]):
    """Fetch OHLCV for all symbols x timeframes."""
    all_data = {}
    for sym in symbols:
        sd = {}
        for tf in timeframes:
            try:
                df = fetch_ohlcv(sym, tf)
                if not df.empty:
                    sd[tf] = df
            except Exception:
                pass
        if sd:
            all_data[sym] = sd
    return all_data


def discover_symbols(min_symbols: int = 55):
    """Get top USDT spot pairs from OKX. Returns {internal: instId}."""
    try:
        url = f"{OKX_BASE}/market/tickers?instType=SPOT"
        data = _api(url)
        usdt_pairs = []
        for t in data:
            inst_id = t.get("instId", "")
            if inst_id.endswith("-USDT"):
                vol = float(t.get("volCcy24h", 0))
                usdt_pairs.append((inst_id, vol))
        usdt_pairs.sort(key=lambda x: -x[1])
        result = {}
        for inst_id, _ in usdt_pairs[:max(min_symbols, 55)]:
            name = okx_to_internal(inst_id)
            result[name] = inst_id
        return result
    except Exception:
        return None
