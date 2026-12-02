"""Bybit perpetual swap data fetcher for US stock tokens - fast, no auth."""
import json, time, urllib.request, urllib.error
import pandas as pd
import pickle, hashlib
from pathlib import Path

BYBIT_BASE = "https://api.bybit.com/v5"


STOCK_CACHE_DIR = Path(__file__).resolve().parents[2] / "cache" / "ohlcv_stocks"
STOCK_CACHE_DIR.mkdir(parents=True, exist_ok=True)

def _stock_key(symbol, timeframe):
    return hashlib.md5(f"stock_{symbol}_{timeframe}".encode()).hexdigest()

def fetch_ohlcv_cached(symbol, timeframe):
    key = _stock_key(symbol, timeframe)
    cf = STOCK_CACHE_DIR / f"{key}.pkl"
    if cf.exists():
        try:
            with open(cf, "rb") as f:
                c = pickle.load(f)
            age = (pd.Timestamp.now() - c["t"]).total_seconds() / 3600
            if age < 72.0:
                c["t"] = pd.Timestamp.now()
                with open(cf, "wb") as fw:
                    pickle.dump(c, fw)
                try:
                    fresh_df = fetch_ohlcv(symbol, timeframe)
                    if fresh_df is not None and len(fresh_df) > 0 and len(c["df"]) > 0:
                        combined = pd.concat([c["df"], fresh_df])
                        combined = combined[~combined.index.duplicated(keep="last")]
                        combined.sort_index(inplace=True)
                        return combined
                except Exception:
                    pass  # API unavailable: return cached data as-is
                return c["df"]
        except:
            return c["df"] if 'c' in dir() else pd.DataFrame()
    try:
        df = fetch_ohlcv(symbol, timeframe)
    except Exception:
        return pd.DataFrame()
    if df is not None and len(df) > 0:
        try:
            with open(cf, "wb") as f:
                pickle.dump({"df": df, "t": pd.Timestamp.now()}, f)
        except:
            pass
    return df if df is not None else pd.DataFrame()

STOCK_SWAP_MAP = {
    # Magnificent 7
    "AAPL": "AAPLUSDT", "AMZN": "AMZNUSDT", "GOOGL": "GOOGLUSDT",
    "MSFT": "MSFTUSDT", "NVDA": "NVDAUSDT", "TSLA": "TSLAUSDT", "META": "METAUSDT",
    # Semiconductors
    "AMD": "AMDUSDT", "INTC": "INTCUSDT", "AVGO": "AVGOUSDT",
    "QCOM": "QCOMUSDT", "TXN": "TXNUSDT", "MU": "MUUSDT",
    # Cloud / SaaS
    "ADBE": "ADBEUSDT", "CRM": "CRMUSDT", "ORCL": "ORCLUSDT",
    "NOW": "NOWUSDT", "SNOW": "SNOWUSDT", "NET": "NETUSDT",
    # Fintech
    "V": "VUSDT", "MA": "MAUSDT", "PYPL": "PYPLUSDT",
    "SQ": "SQUSDT", "COIN": "COINUSDT",
    # Consumer / Retail
    "NFLX": "NFLXUSDT", "DIS": "DISUSDT", "UBER": "UBERUSDT",
    "ABNB": "ABNBUSDT", "BA": "BAUSDT", "NKE": "NKEUSDT",
    "SBUX": "SBUXUSDT", "WMT": "WMTUSDT", "COST": "COSTUSDT",
    # Industrials / Energy
    "CAT": "CATUSDT", "GE": "GEUSDT", "XOM": "XOMUSDT",
    "CVX": "CVXUSDT", "LMT": "LMTUSDT",
    # Healthcare
    "JNJ": "JNJUSDT", "PFE": "PFEUSDT", "UNH": "UNHUSDT",
    "ABBV": "ABBVUSDT", "LLY": "LLYUSDT",
    # EV / Auto
    "RIVN": "RIVNUSDT", "LCID": "LCIDUSDT", "F": "FUSDT",
    # Crypto-related stocks
    "MSTR": "MSTRUSDT", "MARA": "MARAUSDT", "RIOT": "RIOTUSDT",
}

INTERVAL_MAP = {"5m": "5", "15m": "15", "1h": "60", "4h": "240", "1d": "D"}
LIMIT_MAP = {"5m": 200, "15m": 200, "1h": 200, "4h": 200, "1d": 300}
HEADERS = {"User-Agent": "Mozilla/5.0"}


def _api(url, retries=1):
    for a in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read().decode())
                if data.get("retCode") == 0:
                    return data["result"]["list"]
        except Exception:
            if a == retries - 1:
                raise
            time.sleep(0.5)
    return []


def fetch_ohlcv(symbol, timeframe):
    pair = STOCK_SWAP_MAP.get(symbol.upper())
    if not pair:
        return pd.DataFrame()
    interval = INTERVAL_MAP.get(timeframe, "D")
    limit = LIMIT_MAP.get(timeframe, 300)
    url = f"{BYBIT_BASE}/market/kline?category=linear&symbol={pair}&interval={interval}&limit={limit}"
    data = _api(url)
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data, columns=["ts", "open", "high", "low", "close", "vol", "turnover"])
    df = df[["ts", "open", "high", "low", "close", "vol"]]
    for col in ["open", "high", "low", "close", "vol"]:
        df[col] = df[col].astype(float)
    df["timestamp"] = pd.to_datetime(df["ts"].astype("int64"), unit="ms")
    df.set_index("timestamp", inplace=True)
    df.drop(columns=["ts"], inplace=True)
    df.rename(columns={"vol": "volume"}, inplace=True)
    df.sort_index(inplace=True)
    return df


def _fetch_one_stock(sym, timeframes):
    sd = {}
    for tf in timeframes:
        try:
            df = fetch_ohlcv_cached(sym, tf)
            if not df.empty:
                sd[tf] = df
        except Exception:
            pass
    return (sym, sd) if sd else None

def fetch_all_data(symbols, timeframes):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    all_data = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(_fetch_one_stock, sym, timeframes): sym for sym in symbols}
        for future in as_completed(futures):
            result = future.result()
            if result:
                sym, sd = result
                all_data[sym] = sd
    return all_data
