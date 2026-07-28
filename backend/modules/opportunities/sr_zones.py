"""S/R zone detection v8.0 — interaction-cycle tracking, break detection, multi-TF fusion.

Key changes from v7.3:
- Touch = full interaction cycle (approach → contact → reaction → respect), not bar overlap
- Price traversing THROUGH a zone = BREAK, not multiple touches
- Broken zones flip to opposite type (support → resistance, vice versa)
- Per-timeframe independent detection, then multi-TF alignment merging
- Zombie filtering: zones with no interaction in 50 bars are discarded
"""
from dataclasses import dataclass, field
from typing import Optional
import pandas as pd
import numpy as np


# ATR width multipliers per timeframe
ATR_WIDTH = {"1d": 1.5, "4h": 1.2, "1h": 0.8}

# Timeframe weights for multi-TF scoring
TF_WEIGHT = {"1d": 3, "4h": 2, "1h": 1}

# Zombie threshold: bars without interaction before zone is discarded
ZOMBIE_BARS = {"1d": 30, "4h": 50, "1h": 50}


@dataclass
class SRZone:
    """A support or resistance zone with interaction-cycle tracking."""
    zone_type: str          # "support" or "resistance"
    center: float
    upper: float
    lower: float
    timeframe: str
    atr_val: float
    valid_tests: int = 0    # complete interaction cycles where zone HELD
    breaks: int = 0          # times price broke THROUGH the zone
    last_interaction_bar: int = -1
    created_bar: int = 0
    flipped_from: str = ""   # "support" or "resistance" if flipped
    is_active: bool = True
    aligned_tfs: list[str] = field(default_factory=list)  # which TFs align here

    @property
    def strength(self) -> float:
        """0.0-1.0: tests minus breaks, normalized."""
        net = max(0, self.valid_tests - self.breaks * 0.5)
        if net >= 5: return 0.9
        if net >= 3: return 0.7
        if net >= 2: return 0.5
        if net >= 1: return 0.3
        return 0.1

    @property
    def state(self) -> str:
        if not self.is_active:
            return "inactive"
        if self.flipped_from:
            return f"flipped({self.flipped_from})"
        if self.breaks > self.valid_tests:
            return "weakening"
        if self.valid_tests >= 3:
            return "strong"
        if self.valid_tests >= 1:
            return "active"
        return "unconfirmed"

    def contains(self, price: float) -> bool:
        return self.lower <= price <= self.upper

    @property
    def width(self) -> float:
        return self.upper - self.lower

    def distance_to(self, price: float) -> float:
        if self.contains(price):
            return 0.0
        if price > self.upper:
            return price - self.upper
        return price - self.lower


def _extract_swing_values(df, swing_col, price_col):
    mask = df[swing_col].values
    vals = df.loc[mask, price_col].values
    return vals


def _cluster_swings(vals, half_width, zone_type, timeframe, atr_val, bar_offset=0):
    """Cluster nearby swing points into zones. Require ≥2 points."""
    if len(vals) < 2:
        return []
    used = set()
    zones = []
    for i, v in enumerate(vals):
        if i in used:
            continue
        cluster = [v]
        used.add(i)
        for j in range(i + 1, len(vals)):
            if j in used:
                continue
            if abs(float(vals[j]) - float(v)) <= half_width:
                cluster.append(float(vals[j]))
                used.add(j)
        if len(cluster) >= 2:
            median = float(np.median(cluster))
            zones.append(SRZone(
                zone_type=zone_type,
                center=median,
                upper=median + half_width,
                lower=median - half_width,
                timeframe=timeframe,
                atr_val=atr_val,
                created_bar=bar_offset,
            ))
    return zones


def _has_reversal_signal(bar, direction):
    """Check if a bar shows a reversal signal.

    direction: "long" = looking for bullish reversal (support bounce)
               "short" = looking for bearish reversal (resistance rejection)
    """
    open_, high, low, close = bar["open"], bar["high"], bar["low"], bar["close"]
    tr = high - low
    if tr <= 0:
        return False
    body = abs(close - open_)
    upper_wick = high - max(open_, close)
    lower_wick = min(open_, close) - low

    if direction == "long":
        # Bullish reversal: hammer, bullish engulfing
        if lower_wick >= 0.60 * tr and body < 0.3 * tr:
            return True
        if close > open_ and body > 0.3 * tr:
            return True
    else:
        # Bearish reversal: shooting star, bearish engulfing
        if upper_wick >= 0.60 * tr and body < 0.3 * tr:
            return True
        if close < open_ and body > 0.3 * tr:
            return True
    return False


def _bar_body_fully_outside(bar, zone, side):
    """Check if a bar's body (open-close range) is fully outside the zone on given side.

    side: "above" = body entirely above zone.upper
          "below" = body entirely below zone.lower
    """
    body_low = min(bar["open"], bar["close"])
    body_high = max(bar["open"], bar["close"])
    if side == "above":
        return body_low > zone.upper
    else:
        return body_high < zone.lower


def track_zone_interactions(df, zone):
    """Track complete interaction cycles for a zone across the full price history.

    An interaction cycle:
    1. Price is OUTSIDE the zone
    2. Price ENTERS the zone from one side
    3. Price REACTS (reversal signal) AND exits from same side → TEST
       OR Price continues THROUGH and exits far side → BREAK

    Break confirmation: after exiting far side, next bar body fully outside zone.
    """
    if df is None or len(df) < 10:
        return zone

    tests = 0
    breaks = 0
    last_bar = -1

    # State machine: OUTSIDE, INSIDE_PENDING (just entered, watching for reaction/break)
    state = "OUTSIDE"
    entry_side = None  # "above" or "below"
    entry_bar = -1

    scan_start = max(0, len(df) - 80);
    for i in range(scan_start, len(df)):
        bar = df.iloc[i]
        high, low = bar["high"], bar["low"]
        overlaps = low <= zone.upper and high >= zone.lower

        if state == "OUTSIDE":
            if overlaps:
                # Determine entry side based on previous bar close
                prev_close = df.iloc[max(0, i-1)]["close"]
                if prev_close > zone.upper:
                    entry_side = "above"
                elif prev_close < zone.lower:
                    entry_side = "below"
                else:
                    entry_side = "above" if bar["open"] > zone.center else "below"
                state = "INSIDE_PENDING"
                entry_bar = i

        elif state == "INSIDE_PENDING":
            still_inside = overlaps

            if not still_inside:
                # Exited zone. Which side?
                if bar["close"] > zone.upper:
                    exit_side = "above"
                elif bar["close"] < zone.lower:
                    exit_side = "below"
                else:
                    # Wicked out but close inside — stay pending
                    if bar["high"] > zone.upper or bar["low"] < zone.lower:
                        continue
                    state = "OUTSIDE"
                    continue

                if exit_side == entry_side:
                    # Exited same side = zone HELD. Check for reversal signal during stay.
                    had_reversal = False
                    for j in range(entry_bar, min(i + 1, len(df))):
                        b = df.iloc[j]
                        if _has_reversal_signal(b, "long" if zone.zone_type == "support" else "short"):
                            had_reversal = True
                            break
                    if had_reversal:
                        tests += 1
                        last_bar = i
                else:
                    # Exited opposite side = potential BREAK
                    # Confirm: next bar body fully outside
                    confirm_idx = i + 1
                    if confirm_idx < len(df):
                        next_bar = df.iloc[confirm_idx]
                        if _bar_body_fully_outside(next_bar, zone, exit_side):
                            breaks += 1
                            last_bar = confirm_idx

                state = "OUTSIDE"
                entry_side = None

    zone.valid_tests = tests
    zone.breaks = breaks
    zone.last_interaction_bar = last_bar
    return zone


def detect_zones_1tf(df, timeframe="1d", lookback=5):
    """Detect S/R zones on a single timeframe with interaction tracking."""
    from backend.modules.opportunities.indicators import detect_swing_points, calc_atr

    if df is None or len(df) < 30:
        return []

    atr_series = calc_atr(df)
    atr_val = float(atr_series.dropna().iloc[-1]) if len(atr_series.dropna()) > 0 else 0.0
    if atr_val <= 0:
        return []

    width_mult = ATR_WIDTH.get(timeframe, 1.0)
    half_width = atr_val * width_mult / 2.0

    swings = detect_swing_points(df, lookback)

    all_zones = []
    # Build support zones from swing lows
    svals = _extract_swing_values(swings, "swing_low", "low")
    all_zones.extend(_cluster_swings(svals, half_width, "support", timeframe, atr_val))

    # Build resistance zones from swing highs
    rvals = _extract_swing_values(swings, "swing_high", "high")
    all_zones.extend(_cluster_swings(rvals, half_width, "resistance", timeframe, atr_val))

    # Track interactions for each zone
    zombie_limit = ZOMBIE_BARS.get(timeframe, 50)
    for z in all_zones:
        track_zone_interactions(df, z)
        # Zombie filter
        bars_since = len(df) - 1 - z.last_interaction_bar if z.last_interaction_bar >= 0 else 999
        if bars_since > zombie_limit:
            z.is_active = False

    return all_zones


def flip_broken_zones(zones, current_price):
    """After break detection, flip broken zones and track flipped ones.

    A support that was broken (price now below it) → becomes resistance.
    A resistance that was broken (price now above it) → becomes support.
    """
    flipped = []
    for z in zones:
        if not z.is_active:
            continue
        if z.breaks > 0 and z.valid_tests == 0:
            # Pure break with no successful tests — not a real zone, discard
            z.is_active = False
            continue
        if z.breaks > z.valid_tests:
            # Zone is weakening, but check if price has moved past it
            if z.zone_type == "support" and current_price < z.lower:
                # Support broken, price below → flip to resistance
                flipped.append(SRZone(
                    zone_type="resistance",
                    center=z.center,
                    upper=z.upper,
                    lower=z.lower,
                    timeframe=z.timeframe,
                    atr_val=z.atr_val,
                    valid_tests=0,
                    breaks=0,
                    flipped_from="support",
                    created_bar=z.created_bar,
                    last_interaction_bar=z.last_interaction_bar,
                ))
                z.is_active = False
            elif z.zone_type == "resistance" and current_price > z.upper:
                # Resistance broken, price above → flip to support
                flipped.append(SRZone(
                    zone_type="support",
                    center=z.center,
                    upper=z.upper,
                    lower=z.lower,
                    timeframe=z.timeframe,
                    atr_val=z.atr_val,
                    valid_tests=0,
                    breaks=0,
                    flipped_from="resistance",
                    created_bar=z.created_bar,
                    last_interaction_bar=z.last_interaction_bar,
                ))
                z.is_active = False
    return flipped


def align_and_merge(zones_1d, zones_4h, zones_1h):
    """Multi-timeframe alignment and merging.

    Two zones from different TFs are "aligned" if their centers are within
    1× ATR (of the larger TF) of each other.

    Aligned zones merge: intersection of boundaries, multiplied strength.
    """
    all_input = []
    for z in zones_1d:
        if z.is_active:
            all_input.append(("1d", z))
    for z in zones_4h:
        if z.is_active:
            all_input.append(("4h", z))
    for z in zones_1h:
        if z.is_active:
            all_input.append(("1h", z))

    if not all_input:
        return []

    # Group by zone type
    supports = [(tf, z) for tf, z in all_input if z.zone_type == "support"]
    resistances = [(tf, z) for tf, z in all_input if z.zone_type == "resistance"]

    merged = []

    for group, ztype in [(supports, "support"), (resistances, "resistance")]:
        if not group:
            continue

        # Sort by timeframe weight (heavier first)
        group.sort(key=lambda x: -TF_WEIGHT.get(x[0], 1))

        used = set()
        for i, (tf_i, zi) in enumerate(group):
            if i in used:
                continue
            aligned = [(tf_i, zi)]
            used.add(i)
            atr_ref = zi.atr_val

            for j, (tf_j, zj) in enumerate(group):
                if j in used:
                    continue
                if zi.zone_type != zj.zone_type:
                    continue
                # Check alignment: centers within 1× ATR of larger TF
                dist = abs(zi.center - zj.center)
                if dist <= atr_ref:
                    aligned.append((tf_j, zj))
                    used.add(j)

            if len(aligned) == 1:
                # Single-TF zone, no merge needed
                zi.aligned_tfs = list(set([tf_i]))
                merged.append(zi)
            else:
                # Merge: intersection of boundaries
                tfs = [t for t, _ in aligned]
                zones_in = [z for _, z in aligned]
                new_upper = min(z.upper for z in zones_in)
                new_lower = max(z.lower for z in zones_in)
                if new_lower >= new_upper:
                    # No overlap in boundaries — keep the heaviest TF zone
                    zi.aligned_tfs = sorted(set(tfs), key=lambda x: ['1d','4h','1h'].index(x))
                    merged.append(zi)
                    continue

                total_tests = sum(z.valid_tests for z in zones_in)
                total_breaks = sum(z.breaks for z in zones_in)
                tf_mult = min(2.0, 1.0 + 0.5 * (len(tfs) - 1))  # 1TF=1.0, 2TF=1.5, 3TF=2.0

                mz = SRZone(
                    zone_type=ztype,
                    center=(new_upper + new_lower) / 2,
                    upper=new_upper,
                    lower=new_lower,
                    timeframe="merged",
                    atr_val=atr_ref,
                    valid_tests=total_tests,
                    breaks=total_breaks,
                    last_interaction_bar=max(z.last_interaction_bar for z in zones_in),
                    aligned_tfs=sorted(set(tfs), key=lambda x: ['1d','4h','1h'].index(x)),
                )
                # Apply TF multiplier to strength
                mz.valid_tests = int(mz.valid_tests * tf_mult)
                merged.append(mz)

    return merged


def find_best_zone(zones, current_price, direction):
    """Find the best active zone for trade direction.

    For longs: nearest support below price (or flipped-to-support)
    For shorts: nearest resistance above price (or flipped-to-resistance)
    """
    if direction == "long":
        candidates = [z for z in zones if z.is_active and z.lower < current_price]
        if not candidates:
            return None
        # Score: prefer higher (closer to price) + stronger
        candidates.sort(key=lambda z: (-z.upper, -(z.valid_tests - z.breaks)))
        return candidates[0]
    else:
        candidates = [z for z in zones if z.is_active and z.upper > current_price]
        if not candidates:
            return None
        candidates.sort(key=lambda z: (z.lower, -(z.valid_tests - z.breaks)))
        return candidates[0]


def find_target_zone(zones, current_price, direction):
    """Find the best target zone opposite to trade direction.

    For longs: nearest resistance above price
    For shorts: nearest support below price
    """
    if direction == "long":
        candidates = [z for z in zones if z.is_active and z.upper > current_price]
        if not candidates:
            return None
        candidates.sort(key=lambda z: z.lower)
        return candidates[0]
    else:
        candidates = [z for z in zones if z.is_active and z.lower < current_price]
        if not candidates:
            return None
        candidates.sort(key=lambda z: -z.upper)
        return candidates[0]


def detect_sr_zones_mtf(df_1d, df_4h, df_1h):
    """Main API: detect S/R zones across all timeframes with fusion.

    Returns:
        dict with:
        - "all_zones": merged zone list
        - "nearest_support": best support for longs
        - "nearest_resistance": best resistance for shorts
        - "target_resistance": nearest resistance above (for long TP)
        - "target_support": nearest support below (for short TP)
        - "current_price": current close from 1D
    """
    zones_1d = detect_zones_1tf(df_1d, "1d") if df_1d is not None and len(df_1d) >= 30 else []
    zones_4h = detect_zones_1tf(df_4h, "4h") if df_4h is not None and len(df_4h) >= 30 else []
    zones_1h = detect_zones_1tf(df_1h, "1h") if df_1h is not None and len(df_1h) >= 30 else []

    current_price = float(df_1d["close"].iloc[-1]) if df_1d is not None else 0

    # Flip broken zones
    flipped_1d = flip_broken_zones(zones_1d, current_price)
    flipped_4h = flip_broken_zones(zones_4h, current_price)
    flipped_1h = flip_broken_zones(zones_1h, current_price)

    # Merge across timeframes
    all_active = zones_1d + zones_4h + zones_1h + flipped_1d + flipped_4h + flipped_1h
    merged = align_and_merge(
        [z for z in all_active if z.timeframe == "1d" and z.is_active],
        [z for z in all_active if z.timeframe == "4h" and z.is_active],
        [z for z in all_active if z.timeframe == "1h" and z.is_active],
    )

    return {
        "all_zones": merged,
        "nearest_support": find_best_zone(merged, current_price, "long"),
        "nearest_resistance": find_best_zone(merged, current_price, "short"),
        "target_resistance": find_target_zone(merged, current_price, "long"),
        "target_support": find_target_zone(merged, current_price, "short"),
        "current_price": current_price,
    }


def zone_to_dict(zone):
    """Serialize SRZone for API responses."""
    if zone is None:
        return None
    return {
        "type": zone.zone_type,
        "center": round(zone.center, 4),
        "upper": round(zone.upper, 4),
        "lower": round(zone.lower, 4),
        "timeframe": zone.timeframe,
        "touches": zone.valid_tests,
        "breaks": zone.breaks,
        "strength": round(zone.strength, 2),
        "state": zone.state,
        "aligned_tfs": zone.aligned_tfs,
    }
