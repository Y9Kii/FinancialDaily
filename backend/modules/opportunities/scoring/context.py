"""Context scoring indicators (E1-E3, max 5)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_context_funding(rate):
    """E1: Funding rate (0-2)"""
    if rate is None:
        return 1, "no funding data"
    r = rate * 100
    if abs(r) <= 0.05: return 2, f"rate {r:.3f}% normal"
    if abs(r) <= 0.1: return 1, f"rate {r:.3f}% elevated"
    return 0, f"rate {r:.3f}% extreme"


def _score_context_btc(btc_change, direction):
    """E2: BTC correlation (0-2)"""
    if direction == "long" and btc_change > 0: return 2, f"BTC +{btc_change:.1f}% aligned"
    if direction == "short" and btc_change < 0: return 2, f"BTC {btc_change:.1f}% aligned"
    return 1, f"BTC {btc_change:+.1f}% not aligned"


def _score_context_fear_greed(fg):
    """E3: Fear & Greed (0-1)"""
    if fg <= 25 or fg >= 75: return 1, f"FG={fg} extreme (reversal possible)"
    return 0, f"FG={fg} neutral"


# ============================================================
# MAIN SCORING
# ============================================================


# ============================================================
# TRADE LOGIC / BEAR CASE / INVALIDATION GENERATORS
