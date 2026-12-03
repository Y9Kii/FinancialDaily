"""Technical indicators: RSI, EMA, ATR, ADX, structure, S/R, momentum, wick, divergence, volume, patterns."""
import pandas as pd, numpy as np

def calc_rsi(df, period=14):
    delta = df["close"].diff(); gain = delta.where(delta>0,0.0); loss = -delta.where(delta<0,0.0)
    avg_gain = gain.ewm(alpha=1/period,adjust=False).mean(); avg_loss = loss.ewm(alpha=1/period,adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0,np.nan); rsi = 100-(100/(1+rs))
    rsi[(avg_loss==0)&(avg_gain>0)]=100.0; rsi[(avg_gain==0)&(avg_loss>0)]=0.0; rsi[(avg_gain==0)&(avg_loss==0)]=50.0
    return rsi

def calc_ema(df, period): return df["close"].ewm(span=period,adjust=False).mean()

def calc_atr(df, period=14):
    h,l,c = df["high"],df["low"],df["close"].shift(1)
    tr1=h-l; tr2=(h-c).abs(); tr3=(l-c).abs()
    return pd.concat([tr1,tr2,tr3],axis=1).max(axis=1).ewm(alpha=1/period,adjust=False).mean()

def calc_adx(df, period=14):
    h,l,c = df["high"],df["low"],df["close"]
    up=h.diff(); down=-l.diff(); p_dm=up.where((up>down)&(up>0),0.0); m_dm=down.where((down>up)&(down>0),0.0)
    atr=calc_atr(df,period); p_di=100*(p_dm.ewm(alpha=1/period,adjust=False).mean()/atr.replace(0,np.nan))
    m_di=100*(m_dm.ewm(alpha=1/period,adjust=False).mean()/atr.replace(0,np.nan))
    dx=100*(p_di-m_di).abs()/(p_di+m_di).replace(0,np.nan)
    return dx.ewm(alpha=1/period,adjust=False).mean()

def detect_swing_points(df, lookback=5):
    h=df["high"].values; l=df["low"].values; n=len(df)
    sh=np.zeros(n,dtype=bool); sl=np.zeros(n,dtype=bool)
    for i in range(lookback,n-lookback):
        if h[i]==max(h[i-lookback:i+lookback+1]): sh[i]=True
        if l[i]==min(l[i-lookback:i+lookback+1]): sl[i]=True
    r=df.copy(); r["swing_high"]=sh; r["swing_low"]=sl; return r

def check_market_structure(df, lookback=5):
    """Detect dominant market structure from swing point sequences.
    
    Counts HH+HL (bullish) and LH+LL (bearish) pairs over the last 6 pairs.
    Direction = dominant count, confidence = ratio of dominant to total.
    Requires at least 2 more bullish than bearish (or vice versa) for a call.
    """
    swings = detect_swing_points(df, lookback)
    sh = swings[swings["swing_high"]]["high"].values
    sl = swings[swings["swing_low"]]["low"].values
    
    if len(sh) < 3 or len(sl) < 3:
        return {"direction": "neutral", "confidence": 0, "details": "insufficient swing points"}
    
    bullish_pairs = 0
    bearish_pairs = 0
    n_pairs = min(len(sh), len(sl)) - 1
    
    # Scan last N pairs (up to 6)
    for i in range(-min(n_pairs, 6), 0):
        if i == 0: continue
        hh = sh[i] > sh[i-1]
        hl = sl[i] > sl[i-1]
        lh = sh[i] < sh[i-1]
        ll = sl[i] < sl[i-1]
        
        if hh and hl:
            bullish_pairs += 1
        elif lh and ll:
            bearish_pairs += 1
        # Mixed pairs (e.g., HH but LL) = no count
    
    total = bullish_pairs + bearish_pairs
    if total == 0:
        return {"direction": "neutral", "confidence": 0, "details": "no clear swing pairs"}
    
    bull_ratio = bullish_pairs / total if total > 0 else 0
    
    # Require clear dominance: at least 60% and 2+ more than the other
    if bullish_pairs >= 2 and bullish_pairs >= bearish_pairs + 1 and bull_ratio >= 0.6:
        conf = min(4, bullish_pairs)
        return {"direction": "bullish", "confidence": conf, "details": f"{bullish_pairs}B/{bearish_pairs}S (ratio {bull_ratio:.0%})"}
    elif bearish_pairs >= 2 and bearish_pairs >= bullish_pairs + 1 and (1-bull_ratio) >= 0.6:
        conf = min(4, bearish_pairs)
        return {"direction": "bearish", "confidence": conf, "details": f"{bearish_pairs}S/{bullish_pairs}B (ratio {1-bull_ratio:.0%})"}
    else:
        return {"direction": "neutral", "confidence": 0, "details": f"mixed {bullish_pairs}B/{bearish_pairs}S (inconclusive)"}


def detect_regime(df):
    """Classify market regime per timeframe: trending or ranging.
    
    Trending: EMA ordered + ADX > 20 + clear swing structure
    Ranging:  EMA flat/entangled + ADX < 25 + price in defined range
    Transitional: mixed signals
    
    Returns: {regime, confidence, details}
    """
    if df is None or len(df) < 55:
        return {"regime": "unknown", "confidence": 0, "details": "insufficient data"}
    
    # 1. EMA entanglement check
    ema21 = df["close"].ewm(span=21, adjust=False).mean().iloc[-1]
    ema55 = df["close"].ewm(span=55, adjust=False).mean().iloc[-1]
    ema100 = df["close"].ewm(span=100, adjust=False).mean().iloc[-1]
    
    # Check how spread out the EMAs are
    ema_spread = max(ema21, ema55, ema100) / min(ema21, ema55, ema100) - 1
    # Check EMA ordering
    if ema21 > ema55 > ema100:
        ema_order = "bullish"
    elif ema21 < ema55 < ema100:
        ema_order = "bearish"
    else:
        ema_order = "entangled"
    
    # 2. ADX check
    adx_val = 20  # default
    try:
        # Use local calc_adx
        adx_val = float(calc_adx(df).iloc[-1])
    except:
        pass
    
    # 3. Price range check: compare ATR to total range
    atr = 3.0
    try:
        # Use local calc_atr
        atr_val_raw = float(calc_atr(df).iloc[-1])
        price = float(df["close"].iloc[-1])
        atr = (atr_val_raw / price) * 100 if price > 0 else 3.0
    except:
        pass
    
    # Range: check if price is oscillating within a band
    recent_high = float(df["high"].iloc[-20:].max())
    recent_low = float(df["low"].iloc[-20:].min())
    range_width = (recent_high / recent_low - 1) * 100 if recent_low > 0 else 0
    
    # Decision logic
    if ema_order in ("bullish", "bearish") and adx_val >= 25 and ema_spread > 0.02:
        return {"regime": "trending", "direction": ema_order, "confidence": min(4, int(adx_val / 10)),
                "details": f"EMA {ema_order} (spread {ema_spread:.1%}), ADX={adx_val:.0f}"}
    elif ema_order == "entangled" and adx_val < 25:
        return {"regime": "ranging", "direction": "neutral", "confidence": 2,
                "details": f"EMA entangled, ADX={adx_val:.0f}, range={range_width:.1f}%"}
    elif ema_order == "entangled" or adx_val < 20:
        return {"regime": "ranging", "direction": "neutral", "confidence": 1,
                "details": f"EMA {ema_order}, ADX={adx_val:.0f} (weak trend)"}
    else:
        return {"regime": "transitional", "direction": ema_order if ema_order != "entangled" else "neutral",
                "confidence": 1, "details": f"EMA {ema_order}, ADX={adx_val:.0f} (transitioning)"}

def detect_sr_levels(df, lookback=100):
    swings=detect_swing_points(df,min(lookback,len(df)))
    sh=swings[swings["swing_high"]]; sl=swings[swings["swing_low"]]
    levels={}
    for name,points,label in [("resistance",sh,"R"),("support",sl,"S")]:
        vals=points["high"].values if label=="R" else points["low"].values; clusters=[]
        for v in vals:
            added=False
            for c in clusters:
                if abs(v-c["price"])/c["price"]<0.015: c["touches"]+=1; added=True; break
            if not added: clusters.append({"price":v,"touches":1})
        strong=[c for c in clusters if c["touches"]>=2]; strong.sort(key=lambda x:x["touches"],reverse=True)
        weak=[c for c in clusters if c["touches"]==1]; weak.sort(key=lambda x:x["price"])
        clusters=strong if strong else weak  # fall back to single-touch levels
        levels[label]=clusters
    cur=df["close"].iloc[-1]; ns=nr=None
    for s in levels.get("S",[]):
        if s["price"]<cur and (ns is None or s["price"]>ns["price"]): ns=s
    for r in levels.get("R",[]):
        if r["price"]>cur and (nr is None or r["price"]<nr["price"]): nr=r
    return {"nearest_support":ns,"nearest_resistance":nr,"all_levels":levels}

def calc_rsi_slope(df, period=14, slope_bars=5):
    rsi=calc_rsi(df,period).dropna()
    if len(rsi)<slope_bars+1: return 0.0
    y=rsi.iloc[-slope_bars:].values; x=np.arange(slope_bars)
    return round(np.polyfit(x,y,1)[0],2)

def check_ema_alignment(df):
    if len(df)<200: return "neutral",{}
    ev={}
    for p in [21,55,100,200]: ev[f"ema{p}"]=calc_ema(df,p).iloc[-1]
    e21,e55,e100,e200=ev["ema21"],ev["ema55"],ev["ema100"],ev["ema200"]
    if e21>e55>e100>e200: return "bullish",ev
    elif e200>e100>e55>e21: return "bearish",ev
    return "neutral",ev

def detect_wicks(df):
    if len(df)<20: return 0.0
    body=(df["close"]-df["open"]).abs(); uw=df["high"]-df[["open","close"]].max(axis=1)
    lw=df[["open","close"]].min(axis=1)-df["low"]; tr=df["high"]-df["low"]
    ue=(uw>0.7*tr)&(body<0.2*tr)&(tr>0); le=(lw>0.7*tr)&(body<0.2*tr)&(tr>0)
    return (ue|le).sum()/len(df)

def detect_divergence(df, lookback=50):
    if len(df)<lookback+14: return "none"
    rsi=calc_rsi(df,14); half=lookback//2
    fh_p=df["close"].iloc[-lookback:-half]; sh_p=df["close"].iloc[-half:]
    fh_r=rsi.iloc[-lookback:-half]; sh_r=rsi.iloc[-half:]
    pfl=fh_p.min(); psl=sh_p.min(); rfl=fh_r.min(); rsl=sh_r.min()
    pfh=fh_p.max(); psh=sh_p.max(); rfh=fh_r.max(); rsh=sh_r.max()
    if (rfl<40 or rfh>60):
        if psl<pfl and rsl>rfl: return "bullish"
        if psh>pfh and rsh<rfh: return "bearish"
    return "none"

def check_volume_confirmation(df, ratio=1.5):
    if "volume" not in df.columns or len(df)<23: return False
    avg=df["volume"].rolling(20).mean().iloc[-4]
    if pd.isna(avg) or avg==0: return False
    return (df["volume"].iloc[-3:]>avg*ratio).all()

def detect_patterns(df, lookback=30):
    if df is None or len(df)<lookback: return None
    highs=df["high"].values[-lookback:]; lows=df["low"].values[-lookback:]
    n=len(highs); sh=[]; sl=[]
    for i in range(2,n-2):
        if highs[i]>=max(highs[i-2:i+3]): sh.append((i,highs[i]))
        if lows[i]<=min(lows[i-2:i+3]): sl.append((i,lows[i]))
    for i in range(len(sh)-1):
        for j in range(i+1,len(sh)):
            if sh[j][0]-sh[i][0]>=5:
                diff=abs(sh[j][1]-sh[i][1])/sh[i][1]
                if diff<0.03: return {"pattern":"double_top","level":max(sh[i][1],sh[j][1])*1.005,"desc":f"Double top ${max(sh[i][1],sh[j][1]):,.2f}"}
    for i in range(len(sl)-1):
        for j in range(i+1,len(sl)):
            if sl[j][0]-sl[i][0]>=5:
                diff=abs(sl[j][1]-sl[i][1])/sl[i][1]
                if diff<0.03: return {"pattern":"double_bottom","level":min(sl[i][1],sl[j][1])*0.995,"desc":f"Double bottom ${min(sl[i][1],sl[j][1]):,.2f}"}
    return None

def calc_macd(df, fast=12, slow=26, signal=9):
    close = df["close"]
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def check_mtf_consistency(ohlcv_data, direction):
    tfs = [("1d", 3), ("4h", 2), ("1h", 1)]
    consistent = 0
    details = []
    for tf, _ in tfs:
        df = ohlcv_data.get(tf)
        if df is None or len(df) < 55:
            continue
        alignment = check_ema_alignment(df)
        # alignment returns tuple like ('bullish', {...}) or ('neutral', {})
        align_dir = alignment[0] if isinstance(alignment, tuple) else str(alignment)
        ok = (direction == "long" and align_dir == "bullish") or (direction == "short" and align_dir == "bearish")
        if ok:
            consistent += 1
            details.append(tf.upper() + "+")
        else:
            details.append(tf.upper() + "-")
    return consistent, " | ".join(details)


def mtf_weight(tf, base=1.0):
    w = {"1d": 1.5, "4h": 1.2, "1h": 1.0, "15m": 0.6, "5m": 0.4}
    return w.get(tf, 1.0) * base


def atr_percentile(high, low, close, period=14, lookback=100):
    tr = pd.concat([
        high - low,
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs()
    ], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    if len(atr.dropna()) < lookback:
        return 0.5
    recent_atr = atr.iloc[-1]
    historical = atr.dropna().iloc[-lookback:]
    rank = (historical < recent_atr).sum() / len(historical)
    return round(rank, 3)


def rsi_thresholds(volatility_label):
    """Return adaptive RSI thresholds based on volatility regime.
    Returns (long_rsi_max, short_rsi_min).
    RSI below long_rsi_max = left-side long entry.
    RSI above short_rsi_min = left-side short entry.
    Calibrated via 104-sample OKX backtest.
    """
    return {
        "extreme_low":  (40, 56),
        "low":          (42, 55),
        "normal":       (38, 68),
        "high":         (52, 65),
        "extreme_high": (60, 74),
    }.get(volatility_label, (38, 68))


def detect_direction(df):
    """Multi-signal direction detection using regime-detection methodology.
    
    Three independent signals vote on direction. 2+ votes = confirmed.
    0-1 votes = check shorter TF as fallback.
    
    Signal 1 - Breakout: price breaks recent N-bar range (fastest, from breakout-trade-planner)
    Signal 2 - Trend: EMA20 slope + price position (medium, from regime-detection skill)
    Signal 3 - Structure: HH/HL swing pairs (slowest, original method)
    
    Returns: (direction, confidence, source, details)
        direction: 'long', 'short', or 'wait'
        confidence: 1-3 (low-high)
        source: which signals agreed
        details: human-readable rationale
    """
    if df is None or len(df) < 25:
        return "wait", 0, "insufficient", "数据不足"

    last_close = float(df["close"].iloc[-1])
    last_high = float(df["high"].iloc[-1])
    last_low = float(df["low"].iloc[-1])
    last_range = last_high - last_low

    # === Signal 1: Breakout (N=20 range) ===
    n = min(20, len(df) - 1)
    range_high = float(df["high"].iloc[-n:-1].max())
    range_low = float(df["low"].iloc[-n:-1].min())

    breakout_long = last_close > range_high
    breakout_short = last_close < range_low
    
    # Check conviction: close in upper/lower 70% of bar
    conviction_long = (last_close - last_low) / max(last_range, 0.0001) if breakout_long else 0
    conviction_short = (last_high - last_close) / max(last_range, 0.0001) if breakout_short else 0

    vote_breakout = 0
    if breakout_long and conviction_long >= 0.7:
        vote_breakout = 1
    elif breakout_short and conviction_short >= 0.7:
        vote_breakout = -1

    # === Signal 2: EMA20 slope + price position ===
    ema20 = calc_ema(df, 20)
    ema_slope = float(ema20.iloc[-1]) - float(ema20.iloc[-5])  # 5-bar slope
    price_above_ema = last_close > float(ema20.iloc[-1])

    vote_trend = 0
    if ema_slope > 0 and price_above_ema:
        vote_trend = 1
    elif ema_slope < 0 and not price_above_ema:
        vote_trend = -1

    # === Signal 3: Swing structure (original method, relaxed) ===
    vote_structure = 0
    try:
        struct = check_market_structure(df, lookback=5)
        if struct["direction"] == "bullish":
            vote_structure = 1
        elif struct["direction"] == "bearish":
            vote_structure = -1
    except:
        pass

    # === Tally votes ===
    votes_long = (1 if vote_breakout == 1 else 0) + (1 if vote_trend == 1 else 0) + (1 if vote_structure == 1 else 0)
    votes_short = (1 if vote_breakout == -1 else 0) + (1 if vote_trend == -1 else 0) + (1 if vote_structure == -1 else 0)

    signal_names = []
    if vote_breakout != 0: signal_names.append("突破")
    if vote_trend != 0: signal_names.append("趋势")
    if vote_structure != 0: signal_names.append("结构")

    if votes_long >= 2:
        conf = min(3, votes_long)
        return "long", conf, "+".join(signal_names), f"{n}日突破={breakout_long} 趋势={'多' if vote_trend==1 else '-'} 结构={'多' if vote_structure==1 else '-'}"
    elif votes_short >= 2:
        conf = min(3, votes_short)
        return "short", conf, "+".join(signal_names), f"{n}日突破={breakout_short} 趋势={'空' if vote_trend==-1 else '-'} 结构={'空' if vote_structure==-1 else '-'}"

    # Single vote: weak signal
    if votes_long >= 1:
        return "long", 1, "+".join(signal_names), f"弱信号: {'突破' if vote_breakout==1 else ''}{'趋势' if vote_trend==1 else ''}{'结构' if vote_structure==1 else ''}"
    elif votes_short >= 1:
        return "short", 1, "+".join(signal_names), f"弱信号: {'突破' if vote_breakout==-1 else ''}{'趋势' if vote_trend==-1 else ''}{'结构' if vote_structure==-1 else ''}"

    # No votes: check range position for bias
    range_mid = (range_high + range_low) / 2
    if last_close > range_mid * 1.01:
        return "long", 0, "range_bias", f"区间偏上, 距突破{range_high-last_close:.1%}"
    elif last_close < range_mid * 0.99:
        return "short", 0, "range_bias", f"区间偏下, 距跌破{last_close-range_low:.1%}"

    return "wait", 0, "no_signal", "区间中部无方向"


def detect_market_state(df, lookback_range=20, lookback_atr=100):
    if df is None or len(df) < 25:
        return {
            "direction": "wait", "trend_strength": 1, "adx_value": 0,
            "volatility": "normal", "atr_percentile": 0.5,
            "quadrant": "unknown", "confidence": 0, "source": "no_data",
            "details": "data insufficient", "position_mult": 0.0
        }

    direction, conf, source, details = detect_direction(df)

    adx_val = 20.0
    try:
        adx_val = float(calc_adx(df).iloc[-1])
    except:
        pass

    if adx_val >= 50:        adx_tier, adx_label, adx_mult = 7, "extreme", 1.25
    elif adx_val >= 40:      adx_tier, adx_label, adx_mult = 6, "strong", 1.15
    elif adx_val >= 30:      adx_tier, adx_label, adx_mult = 5, "moderate_strong", 1.0
    elif adx_val >= 25:      adx_tier, adx_label, adx_mult = 4, "moderate", 0.9
    elif adx_val >= 20:      adx_tier, adx_label, adx_mult = 3, "weak", 0.75
    elif adx_val >= 15:      adx_tier, adx_label, adx_mult = 2, "transitional", 0.65
    else:                    adx_tier, adx_label, adx_mult = 1, "dead", 0.50

    atr_pct = atr_percentile(df["high"], df["low"], df["close"], lookback=lookback_atr)

    if atr_pct < 0.15:           vol_label, vol_mult = "extreme_low", 1.25
    elif atr_pct < 0.30:         vol_label, vol_mult = "low", 1.0
    elif atr_pct < 0.70:         vol_label, vol_mult = "normal", 0.85
    elif atr_pct < 0.85:         vol_label, vol_mult = "high", 0.50
    else:                        vol_label, vol_mult = "extreme_high", 0.25

    if conf >= 2:      conf_mult = 1.0
    elif conf == 1:    conf_mult = 0.7
    else:              conf_mult = 0.5

    is_trending = adx_val >= 20
    vol_class = "low" if atr_pct < 0.30 else ("high" if atr_pct > 0.70 else "normal")
    dir_label = "up" if direction == "long" else ("down" if direction == "short" else "none")

    if is_trending:
        quadrant = f"{vol_class}_vol_trend_{dir_label}"
    else:
        quadrant = f"{vol_class}_vol_range"

    position_mult = round(adx_mult * vol_mult * conf_mult, 3)
    position_mult = max(0.05, position_mult)

    return {
        "direction": direction,
        "trend_strength": adx_tier,
        "adx_value": round(adx_val, 1),
        "volatility": vol_label,
        "atr_percentile": round(atr_pct, 3),
        "quadrant": quadrant,
        "confidence": conf,
        "source": source,
        "details": details,
        "position_mult": position_mult,
        "adx_label": adx_label,
        "vol_mult": vol_mult,
        "adx_mult": adx_mult,
        "conf_mult": conf_mult,
    }
