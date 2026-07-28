"""Context scoring indicators (E1-E3, max 5)."""
from backend.modules.opportunities.scoring.shared import IndicatorDetail

def _detail(name, label, category, score, max_s, rationale=""):
    return IndicatorDetail(name=name, label=label, category=category, score_0_100=round(score,1), max_score=int(max_s), rationale=rationale)

def _score_context_funding(rate):
    """E1: Funding rate (0-2) — refined thresholds, negative-rate aware."""
    if rate is None:
        return 1, "无资金费率数据"
    r = rate * 100
    abs_r = abs(r)
    tag = "neg" if r < 0 else "pos"
    # Negative funding = shorts pay longs (favourable for long bias)
    if abs_r <= 0.01:
        return 2, f"费率{r:.3f}% 中性({tag})"
    elif abs_r <= 0.05:
        return 1.5, f"费率{r:.3f}% 低({tag})"
    elif abs_r <= 0.1:
        return 1, f"费率{r:.3f}% 中等({tag})"
    else:
        return 0, f"费率{r:.3f}% 极端({tag})"


def _score_context_btc(btc_change, direction):
    """E2: BTC correlation (0-2) — magnitude-sensitive alignment."""
    abs_chg = abs(btc_change)
    aligned = (direction == "long" and btc_change > 0) or (direction == "short" and btc_change < 0)
    if aligned:
        if abs_chg >= 3:
            return 2, f"BTC{btc_change:+.1f}% 强顺风"
        elif abs_chg >= 1:
            return 2, f"BTC{btc_change:+.1f}% 顺风"
        else:
            return 1.5, f"BTC{btc_change:+.1f}% 弱顺风"
    else:
        if abs_chg >= 3:
            return 0, f"BTC{btc_change:+.1f}% 强逆风"
        elif abs_chg >= 1:
            return 0.5, f"BTC{btc_change:+.1f}% 逆风"
        else:
            return 1, f"BTC{btc_change:+.1f}% 弱逆风"


def _score_context_fear_greed(fg):
    """E3: Fear & Greed (0-1) — nuanced extreme detection."""
    if fg <= 15:
        return 1, f"FG={fg} 极度恐惧"
    elif fg <= 25:
        return 1, f"FG={fg} 深度恐惧"
    elif fg >= 85:
        return 1, f"FG={fg} 极度贪婪"
    elif fg >= 75:
        return 0.5, f"FG={fg} 偏高贪婪"
    elif fg <= 35:
        return 0.5, f"FG={fg} 轻度恐惧"
    return 0, f"FG={fg} 中性"


# ============================================================
# MAIN SCORING
# ============================================================


# ============================================================
# TRADE LOGIC / BEAR CASE / INVALIDATION GENERATORS
