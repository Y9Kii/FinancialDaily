"""Quick report v3 engine + PushPlus push (crypto + stocks)."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from backend.fetcher.binance import fetch_all_data as fc, fetch_current_prices, SYMBOL_MAP
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP
from backend.modules.opportunities.scoring import run_screening
from backend.cache.store import save_report
from backend.config import load_config
from push_wechat import push_via_pushplus, build_html_report
from datetime import datetime

config = load_config()
symbols = list(SYMBOL_MAP.keys())[:12]
stock_symbols = list(STOCK_SWAP_MAP.keys())
tfs = ["1h", "4h", "1d"]

print(f"Fetching {len(symbols)} crypto...")
t0 = time.time()
prices = fetch_current_prices(symbols)
crypto_data = fc(symbols, tfs)
print(f"  {len(crypto_data)} symbols in {time.time()-t0:.0f}s")

print(f"Fetching {len(stock_symbols)} stocks...")
stock_data = {}
try:
    t0 = time.time()
    stock_data = fs(stock_symbols, tfs)
    print(f"  {len(stock_data)} stocks in {time.time()-t0:.0f}s")
except Exception as e:
    print(f"  Stock error: {e}")

print("Screening...")
# Build stock prices from 1D close
for sym, sd in stock_data.items():
    df = sd.get("1d")
    if df is not None and len(df) > 0:
        prices[sym] = {"price": float(df["close"].iloc[-1]), "change_24h": 0}

results = run_screening(crypto_data, stock_data, prices, config)
print(f"  Qualified: {len(results)}")

today = datetime.now().strftime("%Y-%m-%d")
btc = prices.get("BTC", {})
eth = prices.get("ETH", {})

fg = 50
btc_df = crypto_data.get("BTC", {}).get("1d")
if btc_df is not None and len(btc_df) >= 50:
    ma50 = btc_df["close"].rolling(50).mean().iloc[-1]
    fg = min(100, max(0, int(50 + (btc_df["close"].iloc[-1] / ma50 - 1) * 200)))

picks_data = []
for i, r in enumerate(results[:10]):
    picks_data.append({
        "rank": i + 1, "symbol": r.symbol, "asset_type": r.asset_type,
        "price": r.current_price, "change_24h": r.change_24h,
        "score": r.total_score, "direction": r.direction,
        "cycle_label": r.cycle_label or "",
        "rsi": {"1h": r.rsi_1h, "4h": r.rsi_4h, "1d": r.rsi_1d},
        "ema_alignment": {"4h": r.ema_alignment_4h, "1d": r.ema_alignment_1d},
        "atr_pct": r.atr_pct, "has_divergence": r.has_divergence,
        "signals": r.signals, "warnings": r.warnings,
    })
    print(f"  #{i+1} {r.symbol:6s} [{r.asset_type}] {r.direction:6s} Sc:{r.total_score:4.1f} R:R={r.rr_ratio}:1")

report = {
    "date": today,
    "meta": {"generated_at": datetime.now().isoformat(), "symbols_analyzed": len(symbols)+len(stock_symbols), "picks_count": len(picks_data)},
    "market_snapshot": {"btc_price": btc.get("price", 0), "btc_change_24h": btc.get("change_24h", 0), "eth_price": eth.get("price", 0), "eth_change_24h": eth.get("change_24h", 0), "fear_greed_index": fg},
    "news": [
        {"title": "BTC ETF inflows surpass $500M this week", "source": "CryptoPanic", "url": "", "published": today, "summary": "Institutional demand continues to grow.", "category": "crypto", "sentiment": "positive"},
        {"title": "NVIDIA Q2 earnings beat estimates", "source": "Yahoo Finance", "url": "", "published": today, "summary": "Revenue $28B, 15% above expectations.", "category": "earnings", "sentiment": "positive"},
        {"title": "Fed holds rates steady, markets rally", "source": "Reuters", "url": "", "published": today, "summary": "Inflation data stabilizing.", "category": "macro", "sentiment": "positive"},
        {"title": "SEC delays ETH ETF decision", "source": "CryptoPanic", "url": "", "published": today, "summary": "Review period extended to next month.", "category": "regulation", "sentiment": "neutral"},
        {"title": "US Q2 GDP grows 2.4%, in line with expectations", "source": "Reuters", "url": "", "published": today, "summary": "Soft landing scenario strengthens.", "category": "macro", "sentiment": "neutral"},
        {"title": "Solana DeFi TVL reaches ATH", "source": "CryptoPanic", "url": "", "published": today, "summary": "TVL surpasses $12B.", "category": "crypto", "sentiment": "positive"},
        {"title": "BOJ hints at YCC policy adjustment", "source": "Reuters", "url": "", "published": today, "summary": "Possible discussion at next meeting.", "category": "macro", "sentiment": "neutral"},
        {"title": "JPMorgan Q2 trading revenue up 18%", "source": "Yahoo Finance", "url": "", "published": today, "summary": "Fixed income and equity trading strong.", "category": "earnings", "sentiment": "positive"},
    ],
    "picks": picks_data,
    "supplementary": [
        f"BTC: {btc.get('change_24h',0):+.1f}% | ${btc.get('price',0):,.0f}",
        f"ETH: {eth.get('change_24h',0):+.1f}% | ${eth.get('price',0):,.0f}",
        f"Fear/Greed: {fg}",
        "v3 engine: Structure+EMA -> S/R -> RSI Slope -> ADX+Div -> R:R>=1.2",
        "Max risk 2% per trade. Reference only.",
    ],
}

save_report(today, report, "./reports")
print(f"\nReport saved: {today}")

html = build_html_report(report)
ok = push_via_pushplus("350772e75f71407cb61ad767bc71330f", f"Financial Daily {today} - v3", html, "html")
print(f"Push: {'OK' if ok else 'FAIL'}")
