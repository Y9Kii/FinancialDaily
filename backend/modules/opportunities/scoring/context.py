"""Context scoring indicators (E1-E3, max 5)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_context_funding(rate):
    """E1: Funding rate (0-2) — refined thresholds, negative-rate aware."""
    if rate is None:
        return 1, "no funding data"
    r = rate * 100
    abs_r = abs(r)
    tag = "neg" if r < 0 else "pos"
    # Negative funding = shorts pay longs (favourable for long bias)
    if abs_r <= 0.01:
        return 2, f"rate {r:.3f}% neutral ({tag})"
    elif abs_r <= 0.05:
        return 1.5, f"rate {r:.3f}% low ({tag})"
    elif abs_r <= 0.1:
        return 1, f"rate {r:.3f}% moderate ({tag})"
    else:
        return 0, f"rate {r:.3f}% extreme ({tag})"


def _score_context_btc(btc_change, direction):
    """E2: BTC correlation (0-2) — magnitude-sensitive alignment."""
    abs_chg = abs(btc_change)
    aligned = (direction == "long" and btc_change > 0) or (direction == "short" and btc_change < 0)
    if aligned:
        if abs_chg >= 3:
            return 2, f"BTC {btc_change:+.1f}% strong tailwind"
        elif abs_chg >= 1:
            return 2, f"BTC {btc_change:+.1f}% aligned"
        else:
            return 1.5, f"BTC {btc_change:+.1f}% mild aligned"
    else:
        if abs_chg >= 3:
            return 0, f"BTC {btc_change:+.1f}% strong headwind"
        elif abs_chg >= 1:
            return 0.5, f"BTC {btc_change:+.1f}% headwind"
        else:
            return 1, f"BTC {btc_change:+.1f}% mild vs"


def _score_context_fear_greed(fg):
    """E3: Fear & Greed (0-1) — nuanced extreme detection."""
    if fg <= 15:
        return 1, f"FG={fg} extreme fear"
    elif fg <= 25:
        return 1, f"FG={fg} deep fear"
    elif fg >= 85:
        return 1, f"FG={fg} extreme greed"
    elif fg >= 75:
        return 0.5, f"FG={fg} elevated greed"
    elif fg <= 35:
        return 0.5, f"FG={fg} mild fear"
    return 0, f"FG={fg} neutral"


# ============================================================
# MAIN SCORING
# ============================================================


# ============================================================
# TRADE LOGIC / BEAR CASE / INVALIDATION GENERATORS
