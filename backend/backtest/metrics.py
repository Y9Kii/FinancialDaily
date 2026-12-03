"""Risk metrics for backtest evaluation."""
import numpy as np
from typing import List, Dict, Tuple

def compute_metrics(daily_returns: List[float], risk_free_rate: float = 0.02) -> Dict:
    """Compute Sharpe, Sortino, Calmar, MDD, VaR, ES from daily returns."""
    if len(daily_returns) < 20:
        return {"error": "Insufficient data (min 20 days)"}
    
    returns = np.array(daily_returns)
    n = len(returns)
    ann_factor = np.sqrt(252)
    
    # Basic stats
    mean_daily = np.mean(returns)
    std_daily = np.std(returns, ddof=1)
    ann_return = mean_daily * 252
    ann_vol = std_daily * ann_factor
    
    # Sharpe
    excess = ann_return - risk_free_rate
    sharpe = excess / ann_vol if ann_vol > 0 else 0
    
    # Sortino (MAR = 0)
    downside = returns[returns < 0]
    downside_std = np.std(downside, ddof=1) if len(downside) > 1 else std_daily
    sortino = ann_return / (downside_std * ann_factor) if downside_std > 0 else 0
    
    # Drawdown & Calmar
    cumulative = np.cumprod(1 + returns)
    peak = np.maximum.accumulate(cumulative)
    dd = (cumulative - peak) / peak
    mdd = abs(np.min(dd))
    calmar = ann_return / mdd if mdd > 0 else 0
    
    # VaR & ES (historical)
    var_95 = np.percentile(returns, 5)
    es_975 = np.mean(returns[returns <= np.percentile(returns, 2.5)]) if any(returns <= np.percentile(returns, 2.5)) else var_95
    
    # Win/Loss
    winners = sum(1 for r in returns if r > 0)
    losers = sum(1 for r in returns if r < 0)
    win_rate = winners / n if n > 0 else 0
    avg_win = np.mean(returns[returns > 0]) if winners > 0 else 0
    avg_loss = abs(np.mean(returns[returns < 0])) if losers > 0 else 0
    profit_factor = (avg_win * winners) / (avg_loss * losers) if (avg_loss * losers) > 0 else 0
    
    # Max drawdown duration (days)
    in_dd = False
    dd_start = 0
    max_dd_duration = 0
    for i in range(len(dd)):
        if dd[i] < 0 and not in_dd:
            in_dd = True
            dd_start = i
        elif dd[i] >= 0 and in_dd:
            in_dd = False
            max_dd_duration = max(max_dd_duration, i - dd_start)
    if in_dd:
        max_dd_duration = max(max_dd_duration, len(dd) - dd_start)
    
    # Risk of ruin: probability of 50% drawdown
    # Simplified: Kelly fraction approach
    edge = mean_daily
    variance = std_daily ** 2
    f_star = edge / variance if variance > 0 else 0  # Kelly fraction
    ruin_prob = np.exp(-2 * 0.5 * f_star / variance) if variance > 0 and f_star > 0 else 0.5
    
    # Equity curve
    equity = 100 * cumulative
    
    return {
        "sharpe": round(sharpe, 3),
        "sortino": round(sortino, 3),
        "calmar": round(calmar, 3),
        "ann_return_pct": round(ann_return * 100, 1),
        "ann_vol_pct": round(ann_vol * 100, 1),
        "max_drawdown_pct": round(mdd * 100, 1),
        "max_dd_duration_days": max_dd_duration,
        "var_95_daily_pct": round(var_95 * 100, 2),
        "es_975_daily_pct": round(es_975 * 100, 2),
        "win_rate_pct": round(win_rate * 100, 1),
        "profit_factor": round(profit_factor, 2),
        "total_return_pct": round((equity[-1] / equity[0] - 1) * 100, 1),
        "ruin_prob_50pct": round(ruin_prob, 4),
        "n_days": n,
        "equity_curve": [round(float(e), 2) for e in equity[-10:]],  # last 10 points
    }
