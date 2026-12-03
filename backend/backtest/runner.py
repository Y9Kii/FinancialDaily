"""P2: Historical backtest runner using multi-snapshot simulation."""
import sys, os, time
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.fetcher.multi_crypto import get_dynamic_symbol_map, fetch_all_data as fc, fetch_current_prices
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP
from backend.modules.opportunities.scoring import run_screening
from backend.config import load_config
from backend.backtest.metrics import compute_metrics


def run_multi_period_backtest(n_periods: int = 10, top_k: int = 5):
    """Run scoring on N different time periods using data trimming.
    
    Creates snapshots by trimming bars from current OHLCV data,
    simulating what the system would have recommended at past points.
    """
    config = load_config()
    symbols = list(get_dynamic_symbol_map().keys())[:15]
    stock_symbols = list(STOCK_SWAP_MAP.keys())[:10]
    tfs = ["1h", "4h", "1d"]
    
    print(f"Fetching data for {len(symbols)} crypto + {len(stock_symbols)} stocks...")
    t0 = time.time()
    prices = fetch_current_prices(symbols)
    crypto_data = fc(symbols, tfs)
    stock_data = {}
    try:
        stock_data = fs(stock_symbols, tfs)
    except:
        pass
    for sym, sd in stock_data.items():
        df = sd.get("1d")
        if df is not None and len(df) > 0:
            prices[sym] = {"price": float(df["close"].iloc[-1]), "change_24h": 0}
    print(f"  Data fetched in {time.time()-t0:.0f}s")
    
    record = {"dates": [], "top_symbols": [], "equity": [100.0], "metrics": None}
    
    # Current snapshot
    pools = run_screening(crypto_data, stock_data, prices, config)
    current_top = (pools["trend"] + pools["range"])[:top_k]
    record["dates"].append("today")
    record["top_symbols"].append([r.symbol for r in current_top])
    
    print(f"\nRunning {n_periods} historical snapshots...")
    print(f"  Period 0 (today): {[r.symbol for r in current_top]}")
    
    for period in range(1, n_periods + 1):
        trim_bars = period * 5
        
        trimmed_crypto = {}
        for sym, tf_data in crypto_data.items():
            trimmed_tf = {}
            for tf, df in tf_data.items():
                if df is not None and len(df) > trim_bars:
                    trimmed_tf[tf] = df.iloc[:-trim_bars].copy()
                else:
                    trimmed_tf[tf] = df
            trimmed_crypto[sym] = trimmed_tf
        
        trimmed_stocks = {}
        for sym, tf_data in stock_data.items():
            trimmed_tf = {}
            for tf, df in tf_data.items():
                if df is not None and len(df) > trim_bars:
                    trimmed_tf[tf] = df.iloc[:-trim_bars].copy()
                else:
                    trimmed_tf[tf] = df
            trimmed_stocks[sym] = trimmed_tf
        
        trimmed_prices = {}
        for sym, tf_data in trimmed_crypto.items():
            df = tf_data.get("1d")
            if df is not None and len(df) > 0:
                trimmed_prices[sym] = {"price": float(df["close"].iloc[-1]), "change_24h": 0}
        for sym, tf_data in trimmed_stocks.items():
            df = tf_data.get("1d")
            if df is not None and len(df) > 0:
                trimmed_prices[sym] = {"price": float(df["close"].iloc[-1]), "change_24h": 0}
        
        try:
            pools = run_screening(trimmed_crypto, trimmed_stocks, trimmed_prices, config)
            top = (pools["trend"] + pools["range"])[:top_k]
            
            if period == 1 and current_top:
                pnl_sum = 0.0
                for r in current_top:
                    old_p = trimmed_prices.get(r.symbol, {}).get("price", r.price)
                    if old_p and old_p > 0:
                        if r.direction == "long":
                            ret = (r.price / old_p - 1) * 100
                        else:
                            ret = (old_p / r.price - 1) * 100
                        pnl_sum += ret / len(current_top)
                new_equity = record["equity"][-1] * (1 + pnl_sum / 100)
                record["equity"].append(round(new_equity, 2))
            
            print(f"  Period {period} (-{trim_bars} bars): {[r.symbol for r in top]}")
            record["dates"].append(f"-{trim_bars} bars")
            record["top_symbols"].append([r.symbol for r in top])
            
        except Exception as e:
            print(f"  Period {period} error: {e}")
    
    if len(record["equity"]) > 1:
        daily_rets = []
        for i in range(1, len(record["equity"])):
            ret = (record["equity"][i] / record["equity"][i-1] - 1)
            daily_rets.append(ret)
        if len(daily_rets) >= 3:
            record["metrics"] = compute_metrics(daily_rets)
    
    return record
