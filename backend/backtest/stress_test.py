"""Historical scenario stress testing with realistic gap risk and full allocation."""
from typing import List, Dict
import numpy as np

SCENARIOS = {
    "1987 Black Monday": {
        "equity_shock": -0.22, "vol_mult": 5.0, "correlation": 1.0,
        "gap_factor": 0.25, "liquidity_haircut": 0.30,
        "desc": "SPX -22% in one day, circuit breakers triggered"
    },
    "2008 GFC": {
        "equity_shock": -0.45, "vol_mult": 3.0, "correlation": 1.0,
        "gap_factor": 0.35, "liquidity_haircut": 0.40,
        "desc": "SPX -45% peak-to-trough, credit markets frozen"
    },
    "2020 COVID Crash": {
        "equity_shock": -0.34, "vol_mult": 4.0, "correlation": 1.0,
        "gap_factor": 0.20, "liquidity_haircut": 0.25,
        "desc": "SPX -34% in 22 days, VIX > 80"
    },
    "2022 Bond Rout": {
        "equity_shock": -0.20, "vol_mult": 2.5, "correlation": 0.8,
        "gap_factor": 0.10, "liquidity_haircut": 0.15,
        "desc": "Bonds + equities down together"
    },
    "+1sigma Vol Shock": {
        "equity_shock": -0.10, "vol_mult": 1.7, "correlation": 0.9,
        "gap_factor": 0.05, "liquidity_haircut": 0.10,
        "desc": "Volatility spike without crash"
    },
}


def run_stress_test(picks: List[Dict], total_nav: float = 10000, full_allocation: bool = True) -> List[Dict]:
    """Apply historical scenarios with realistic gap risk.
    
    Args:
        picks: list of {symbol, direction, position_pct, atr_pct, risk_tags}
        total_nav: total account value in dollars
        full_allocation: if True, allocate 100% of NAV proportionally by score.
                         if False, use recommended position_pct as-is.
    """
    if not picks:
        return [{"scenario": "No picks", "equity_shock": "-", "portfolio_pnl": "$0", "portfolio_pnl_pct": "0%", "post_stress_nav": f"${total_nav:,.0f}", "verdict": "NONE", "desc": ""}]
    
    # Determine allocation
    if full_allocation:
        # Allocate 100% of NAV proportionally by position_pct
        total_pct = sum(p.get("position_pct", 2.0) for p in picks)
        if total_pct > 0:
            scale = 100.0 / total_pct  # scale to 100% total allocation
        else:
            scale = 1.0
    else:
        scale = 1.0
    
    results = []
    
    for scenario_name, params in SCENARIOS.items():
        total_loss = 0
        
        for pick in picks:
            base_pct = pick.get("position_pct", 2.0) / 100
            allocated_pct = min(base_pct * scale, 0.20)  # cap at 20% single position
            position_value = total_nav * allocated_pct
            
            direction = pick.get("direction", "long")
            atr = pick.get("atr_pct", 3.0) / 100
            shock = abs(params["equity_shock"])
            
            # === Realistic loss modeling ===
            
            # Gap risk: stop-loss doesn't execute at stop price
            # The actual exit price is stop * (1 + gap_factor) for longs
            # or stop * (1 - gap_factor) for shorts
            gap_mult = 1 + params["gap_factor"]
            
            if direction == "long":
                # Long position in crash: price gaps through stop
                # Loss = position_value * (shock + gap_factor * shock)
                # The gap_factor represents how much WORSE than the shock the fill is
                gap_loss = position_value * shock * gap_mult
            else:
                # Short position in crash: theoretically makes money
                # But shorts get squeezed, borrow costs spike, liquidity vanishes
                # Net gain is much less than theoretical
                gap_loss = position_value * shock * 0.3  # only capture 30% of theoretical gain
            
            # Vol expansion: wider stops = bigger losses when hit
            vol_mult = params["vol_mult"]
            vol_loss = position_value * atr * vol_mult * 2  # 2x ATR stop with vol expansion
            
            # Correlation -> 1: everything moves together
            if params["correlation"] >= 0.9:
                corr_extra = position_value * shock * 0.3  # additional loss beyond equity shock
            else:
                corr_extra = position_value * shock * 0.1
            
            # Liquidity: can't exit at quoted prices, additional haircut
            liq_loss = position_value * shock * params["liquidity_haircut"]
            
            # Total position loss: sum of all components for correlated crash
            if direction == "long":
                position_loss = gap_loss + vol_loss + corr_extra + liq_loss
            else:
                # Shorts gain but with severe limitations
                position_loss = -gap_loss + vol_loss + corr_extra
            
            total_loss += position_loss
        
        pnl_pct = -total_loss / total_nav * 100
        post_nav = total_nav - total_loss
        
        # Verdict based on realistic assessment
        if pnl_pct < -40:
            verdict = "CRITICAL"
        elif pnl_pct < -25:
            verdict = "HIGH"
        elif pnl_pct < -15:
            verdict = "MEDIUM"
        else:
            verdict = "LOW"
        
        results.append({
            "scenario": scenario_name,
            "equity_shock": f"{params['equity_shock']*100:+.0f}%",
            "vol_mult": f"{params['vol_mult']:.1f}x",
            "gap_factor": f"{params['gap_factor']*100:.0f}%",
            "portfolio_pnl": f"${-total_loss:+,.0f}",
            "portfolio_pnl_pct": f"{pnl_pct:+.1f}%",
            "post_stress_nav": f"${post_nav:,.0f}",
            "verdict": verdict,
            "desc": params["desc"],
        })
    
    return results


def reverse_stress_test(picks: List[Dict], total_nav: float = 10000, fatal_drawdown: float = -0.5, full_allocation: bool = True) -> str:
    """Find the equity shock that causes fatal drawdown."""
    fatal_nav = total_nav * (1 + fatal_drawdown)
    
    if full_allocation:
        total_pct = sum(p.get("position_pct", 2.0) for p in picks)
        scale = 100.0 / total_pct if total_pct > 0 else 1.0
    else:
        scale = 1.0
    
    total_exposure = 0
    for pick in picks:
        pct = pick.get("position_pct", 2.0) / 100 * scale
        total_exposure += total_nav * min(pct, 0.20)
    
    if total_exposure <= 0:
        return "No positions to stress"
    
    # With gap risk, the effective loss multiplier is ~1.5x the equity shock
    effective_multiplier = 1.5
    shock_to_ruin = (total_nav - fatal_nav) / (total_exposure * effective_multiplier)
    
    n_longs = sum(1 for p in picks if p.get("direction") == "long")
    n_shorts = sum(1 for p in picks if p.get("direction") == "short")
    
    return (
        f"Portfolio fatal at equity shock of {shock_to_ruin*100:.1f}%. "
        f"Total exposure: ${total_exposure:,.0f} ({total_exposure/total_nav*100:.1f}% of NAV). "
        f"Composition: {n_longs} longs + {n_shorts} shorts. "
        f"Gap risk multiplier: {effective_multiplier:.1f}x."
    )


def portfolio_concentration_check(picks: List[Dict]) -> Dict:
    """Check portfolio concentration risk (risk-management Step 5)."""
    if not picks:
        return {"status": "No positions"}
    
    sorted_picks = sorted(picks, key=lambda p: p.get("position_pct", 0), reverse=True)
    
    top3_share = sum(p.get("position_pct", 0) for p in sorted_picks[:3])
    max_single = sorted_picks[0].get("position_pct", 0) if sorted_picks else 0
    
    n_longs = sum(1 for p in picks if p.get("direction") == "long")
    n_shorts = sum(1 for p in picks if p.get("direction") == "short")
    net_exposure = sum(p.get("position_pct", 0) for p in picks if p.get("direction") == "long") -                    sum(p.get("position_pct", 0) for p in picks if p.get("direction") == "short")
    
    flags = []
    if max_single > 10: flags.append(f"Single position {max_single:.0f}% > 10% cap")
    if top3_share > 40: flags.append(f"Top-3 concentration {top3_share:.0f}% > 40% cap")
    if abs(net_exposure) > 25: flags.append(f"Net exposure {net_exposure:+.0f}% exceeds 25% limit")
    if n_longs > 7 and n_shorts < 2: flags.append(f"Long-biased: {n_longs} longs vs {n_shorts} shorts")
    
    return {
        "max_single_pct": max_single,
        "top3_concentration_pct": top3_share,
        "net_exposure_pct": net_exposure,
        "n_longs": n_longs,
        "n_shorts": n_shorts,
        "flags": flags if flags else ["All checks passed"],
        "status": "FLAG" if flags else "OK",
    }
