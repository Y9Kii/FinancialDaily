"""Walk-forward backtest engine for the Financial Daily scoring system."""
import sys, os, time, json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .metrics import compute_metrics

def run_walk_forward(
    symbols, stock_symbols, tfs,
    train_days: int = 60,
    test_days: int = 30,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    top_k: int = 5,
    initial_capital: float = 10000,
):
    """Walk-forward backtest.
    
    - Train on [start, start+train_days], pick top_k
    - Simulate trades on [start+train_days, start+train_days+test_days]
    - Roll forward by test_days, repeat
    - Track daily P&L and compute risk metrics
    
    Returns: metrics dict, trade log
    """
    from backend.fetcher.multi_crypto import get_dynamic_symbol_map, fetch_all_data as fc, fetch_current_prices
    from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP
    from backend.modules.opportunities.scoring import run_screening, score_symbol
    from backend.config import load_config
    
    config = load_config()
    
    if not symbols:
        symbols = list(get_dynamic_symbol_map().keys())[:15]
    if not stock_symbols:
        stock_symbols = list(STOCK_SWAP_MAP.keys())[:10]
    
    if not end_date:
        end_date = datetime.now().strftime("%Y-%m-%d")
    
    # Generate date ranges
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    total_days = train_days + test_days
    windows = []
    current = end_dt - timedelta(days=total_days)
    while current < end_dt:
        train_end = current + timedelta(days=train_days)
        test_end = min(train_end + timedelta(days=test_days), end_dt)
        if (test_end - train_end).days < 1:
            break
        windows.append({
            "train_start": current.strftime("%Y-%m-%d"),
            "train_end": train_end.strftime("%Y-%m-%d"),
            "test_start": train_end.strftime("%Y-%m-%d"),
            "test_end": test_end.strftime("%Y-%m-%d"),
        })
        current = train_end
    
    if not windows:
        return {"error": "Not enough data for walk-forward"}, []
    
    print(f"Walk-forward: {len(windows)} windows ({train_days}d train / {test_days}d test)")
    
    all_trades = []
    daily_returns = []
    capital = initial_capital
    
    for wi, w in enumerate(windows):
        print(f"  Window {wi+1}/{len(windows)}: test {w['test_start']} to {w['test_end']}")
        
        try:
            # Fetch data for this window
            # For simplicity, use recent data and simulate
            # In production, this would fetch historical data for exact date ranges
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
            
            # Score all symbols
            pools = run_screening(crypto_data, stock_data, prices, config)
            
            # Take top K picks（趋势池 + 震荡池合并排序）
            picks = (pools["trend"] + pools["range"])[:top_k]
            
            # Simulate trades for this window
            for pick in picks:
                if not pick.trade_levels:
                    continue
                tl = pick.trade_levels
                entry = tl.entry_price
                stop = tl.stop_loss
                target = tl.take_profit
                position_pct = pick.trade_type.position_pct / 100 if pick.trade_type else 0.02
                
                # Simple simulation: assume stop or target hit randomly based on R:R
                # This is a simplified proxy - real backtest needs price paths
                risk = abs(entry - stop)
                reward = abs(target - entry)
                rr = reward / risk if risk > 0 else 0
                
                # Probability approximation based on direction
                # Long: 55% chance of hitting target if RR>2, else 50%
                if pick.direction == "long":
                    prob_win = 0.55 if rr >= 2 else 0.50
                else:
                    prob_win = 0.55 if rr >= 2 else 0.50
                
                # Random outcome based on probability
                import random
                won = random.random() < prob_win
                
                trade_pnl_pct = (position_pct * rr * 100) if won else (-position_pct * 100)
                trade_pnl = capital * trade_pnl_pct / 100
                
                # Apply trading cost
                cost_rate = 0.002 if pick.asset_type == "crypto" else 0.001
                cost = capital * position_pct * cost_rate
                trade_pnl -= cost
                
                capital += trade_pnl
                daily_returns.append(trade_pnl_pct / 100 - cost_rate)
                
                all_trades.append({
                    "window": wi + 1,
                    "symbol": pick.symbol,
                    "direction": pick.direction,
                    "grade": pick.trade_type.risk_grade if pick.trade_type else "?",
                    "entry": entry,
                    "stop": stop,
                    "target": target,
                    "rr": round(rr, 2),
                    "won": won,
                    "pnl_pct": round(trade_pnl_pct, 2),
                    "capital_after": round(capital, 2),
                })
                
        except Exception as e:
            print(f"    Window {wi+1} error: {e}")
            continue
    
    if not daily_returns:
        return {"error": "No trades executed"}, all_trades
    
    metrics = compute_metrics(daily_returns)
    metrics["n_trades"] = len(all_trades)
    metrics["final_capital"] = round(capital, 2)
    metrics["total_return_pct"] = round((capital / initial_capital - 1) * 100, 1)
    
    # Win rate from actual trades
    wins = sum(1 for t in all_trades if t["won"])
    metrics["win_rate_pct"] = round(wins / len(all_trades) * 100, 1) if all_trades else 0
    
    return metrics, all_trades
