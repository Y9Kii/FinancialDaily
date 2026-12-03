import pandas as pd
import numpy as np
from backend.modules.opportunities.indicators import calc_rsi, calc_ema, check_ema_alignment


def test_calc_rsi_all_gains_returns_100():
    """Continuous gains should push RSI to 100."""
    df = pd.DataFrame({"close": [10.0 + i for i in range(20)]})
    rsi = calc_rsi(df, period=14)
    assert rsi.iloc[-1] > 90


def test_calc_rsi_all_losses_returns_0():
    """Continuous losses should push RSI near 0."""
    df = pd.DataFrame({"close": [100.0 - i for i in range(20)]})
    rsi = calc_rsi(df, period=14)
    assert rsi.iloc[-1] < 10


def test_calc_rsi_stable_returns_50():
    """Stable prices should keep RSI near 50."""
    df = pd.DataFrame({"close": [50.0] * 30})
    rsi = calc_rsi(df, period=14)
    assert 45 < rsi.iloc[-1] < 55


def test_calc_ema_standard():
    df = pd.DataFrame({"close": [10.0, 12.0, 14.0, 16.0, 18.0]})
    ema = calc_ema(df, period=3)
    assert ema.iloc[-1] > df["close"].iloc[-2]


def test_ema_alignment_bullish():
    """EMA21 > EMA55 > EMA100 > EMA200 = bullish."""
    n = 300
    prices = np.linspace(100, 200, n)
    df = pd.DataFrame({"close": prices})
    alignment, vals = check_ema_alignment(df)
    assert alignment == "bullish"
    assert vals["ema21"] > vals["ema200"]


def test_ema_alignment_bearish():
    """EMA200 > EMA100 > EMA55 > EMA21 = bearish."""
    n = 300
    prices = np.linspace(200, 100, n)
    df = pd.DataFrame({"close": prices})
    alignment, vals = check_ema_alignment(df)
    assert alignment == "bearish"


def test_ema_alignment_insufficient_data():
    """Less than 200 bars returns neutral."""
    df = pd.DataFrame({"close": [100.0] * 50})
    alignment, vals = check_ema_alignment(df)
    assert alignment == "neutral"
    assert vals == {}
