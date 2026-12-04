"""Generate daily report with real news + v6 scoring."""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));os.chdir(os.path.dirname(os.path.abspath(__file__)))
from backend.fetcher.multi_crypto import fetch_all_data as fc  # OHLCV: OKX priority with cache
from backend.fetcher.multi_crypto import fetch_current_prices, get_dynamic_symbol_map
from backend.fetcher.bybit_stocks import fetch_all_data as fs, STOCK_SWAP_MAP
from backend.modules.news import fetch_all_news, translate_news
from backend.modules.opportunities.scoring import run_screening, Scorecard, IndicatorDetail
from backend.cache.store import save_report
from backend.config import load_config
from datetime import datetime

config = load_config()
DYNAMIC_SYMBOL_MAP = get_dynamic_symbol_map()
symbols = list(DYNAMIC_SYMBOL_MAP.keys())
stock_symbols = list(STOCK_SWAP_MAP.keys())
tfs = ["1h", "4h", "1d"]

print(f"Fetching {len(symbols)} crypto...")
t0 = time.time()
try: prices = fetch_current_prices(symbols)
except Exception as e: print(f"  Live price fetch failed ({e}), using OHLCV close"); prices = {}
crypto_data = fc(symbols, tfs)
print(f"  {len(crypto_data)} symbols in {time.time()-t0:.0f}s")
# Fallback: extract prices from OHLCV for symbols missing live price
for sym, dfs in crypto_data.items():
    if sym not in prices or not prices.get(sym, {}).get("price"):
        df_1d = dfs.get("1d")
        if df_1d is not None and len(df_1d) > 0:
            prices[sym] = {"price": float(df_1d["close"].iloc[-1]), "change_24h": 0}

print(f"Fetching {len(stock_symbols)} stocks...")
stock_data = {}; t0 = time.time()
try: stock_data = fs(stock_symbols, tfs); print(f"  {len(stock_data)} stocks in {time.time()-t0:.0f}s")
except Exception as e: print(f"  Stock error: {e}")

for sym, sd in stock_data.items():
    df = sd.get("1d")
    if df is not None and len(df) > 0: prices[sym] = {"price": float(df["close"].iloc[-1]), "change_24h": 0}

print("Fetching news...")
news_items = fetch_all_news(10)
news_data = [n.to_dict() for n in news_items]
print(f"  {len(news_data)} top impact news (ZH)")

print("Screening...")
pools = run_screening(crypto_data, stock_data, prices, config)
trend_results = pools["trend"]
range_results = pools["range"]

today = datetime.now().strftime("%Y-%m-%d")
btc = prices.get("BTC", {}); eth = prices.get("ETH", {})
# 恐惧贪婪代理：BTC 相对 50 日均线的偏离度（不是 alternative.me 的真实指数）
fg = 50
btc_df = crypto_data.get("BTC", {}).get("1d")
if btc_df is not None and len(btc_df) >= 50:
    ma50 = float(btc_df["close"].rolling(50).mean().iloc[-1])
    if ma50 > 0:
        deviation = float(btc_df["close"].iloc[-1]) / ma50 - 1
        fg = min(100, max(0, int(50 + deviation * 200)))

# === A 股扫盘（BaoStock，带本地缓存）===
cn_cfg = getattr(config, "cn", {}) or {}
cn_count = 0
if cn_cfg.get("enabled", False):
    try:
        from backend.backtest.universe import cn_symbols
        from backend.fetcher.ashare import fetch_all as fetch_ashare
        from backend.modules.opportunities.scoring import score_symbol

        limit = int(cn_cfg.get("limit", 30))
        days = int(cn_cfg.get("days", 400))
        syms = cn_symbols()[:limit]
        print(f"Fetching {len(syms)} A-shares...")
        cn_data = fetch_ashare(syms, days=days)
        cn_cards = []
        for sym, tf in cn_data.items():
            if "1h" not in tf or tf["1h"].empty:
                continue
            price = float(tf["1h"]["close"].iloc[-1])
            card = score_symbol(
                sym, "stock", tf, {sym: {"price": price, "change_24h": 0}},
                btc.get("change_24h", 0), fg, market="cn",
            )
            if card is None or card.direction in ("wait", "short"):
                continue  # A 股不做空
            cn_cards.append(card)
        for c in cn_cards:
            (range_results if getattr(c, "market_type", "trend") == "range" else trend_results).append(c)
        cn_count = len(cn_cards)
        print(f"  A 股：抓取 {len(cn_data)} 只，入选 {cn_count} 只")
    except Exception as e:
        print(f"  A 股失败：{type(e).__name__}: {e}")


def _gate_pass(rec):
    """精选门槛：结构得分 ≥10/12 且 ADX 得分 ≥6/8（约 ADX≥30）。

    依据 2026-12-04 实验：该组合在弱市/震荡市显著提升 Top10 收益，
    但强趋势行情会跑输——因此只作为可选模式，不替换默认列表。
    """
    d = {x.name: float(x.score_0_100) for x in getattr(rec, "details", [])}
    return d.get("A1_structure", 0) >= 10 and d.get("A3_adx", 0) >= 6


def _make_pick(r, rank):
    return {"rank":rank,"symbol":r.symbol,"asset_type":r.asset_type,"market":getattr(r,"market",""),"gate_pass":_gate_pass(r),"price":r.price,"change_24h":r.change_24h,"score":getattr(r,"score_display",r.total),"score_model":r.total,"score_hand":getattr(r,"total_hand",0),"direction":r.direction,"cycle_label":r.cycle_label or "","rsi":{"1h":None,"4h":None,"1d":None},"ema_alignment":{"4h":"neutral","1d":"neutral"},"atr_pct":0,"has_divergence":"none","signals":r.signals,"warnings":r.warnings,"details":[{"name":d.name,"label":d.label,"score":d.score_0_100,"rationale":d.rationale} for d in r.details],"trade_type":{"trend_mode":r.trade_type.trend_mode,"entry_mode":r.trade_type.entry_mode,"risk_grade":r.trade_type.risk_grade,"position_pct":r.trade_type.position_pct,"rr_multiplier":r.trade_type.rr_multiplier} if r.trade_type else None,"risk_tags":r.risk_tags,"ex_tags":r.ex_tags,"score_raw":r.total_raw,"trade_logic":r.trade_logic,"bear_case":r.bear_case,"invalidation":r.invalidation,"trade_levels":{"entry_price":r.trade_levels.entry_price,"stop_loss":r.trade_levels.stop_loss,"take_profit":r.trade_levels.take_profit,"entry_cycle":r.trade_levels.entry_cycle,"entry_rationale":r.trade_levels.entry_rationale,"stop_rationale":r.trade_levels.stop_rationale,"target_rationale":r.trade_levels.target_rationale,"partial_tp_enabled":r.trade_levels.partial_tp_enabled,"partial_tp1":r.trade_levels.partial_tp1,"partial_tp1_ratio":r.trade_levels.partial_tp1_ratio,"partial_tp1_rationale":r.trade_levels.partial_tp1_rationale,"partial_tp2":r.trade_levels.partial_tp2,"move_stop_to_entry":r.trade_levels.move_stop_to_entry,"rr_tp2":r.trade_levels.rr_tp2} if r.trade_levels else None}

trend_picks = [_make_pick(r, i+1) for i, r in enumerate(trend_results)]
range_picks = [_make_pick(r, i+1) for i, r in enumerate(range_results)]
all_picks = trend_picks + range_picks
all_picks.sort(key=lambda x: x["score"], reverse=True)
for i, p in enumerate(all_picks):
    p["rank"] = i + 1

print(f"\n=== 趋势市 ({len(trend_picks)} picks) ===")
for p in trend_picks:
    print(f"  #{p['rank']:<3d} {p['symbol']:6s} [{p['asset_type']}] {p['direction']:6s} Sc:{p['score']:5.1f}")

print(f"\n=== 震荡市 ({len(range_picks)} picks) ===")
for p in range_picks:
    print(f"  #{p['rank']:<3d} {p['symbol']:6s} [{p['asset_type']}] {p['direction']:6s} Sc:{p['score']:5.1f}")

report = {"date":today,"meta":{"generated_at":datetime.now().isoformat(),"symbols_analyzed":len(symbols)+len(stock_symbols),"trend_count":len(trend_picks),"range_count":len(range_picks),"picks_count":len(all_picks),"strict_count":sum(1 for p in all_picks if p.get("gate_pass")),"cn_count":cn_count},"market_snapshot":{"btc_price":btc.get("price",0),"btc_change_24h":btc.get("change_24h",0),"eth_price":eth.get("price",0),"eth_change_24h":eth.get("change_24h",0),"fear_greed_index":fg},"news":news_data,"trend_picks":trend_picks,"range_picks":range_picks,"picks":all_picks,"supplementary":[f"BTC: {btc.get('change_24h',0):+.1f}% | ${btc.get('price',0):,.0f}",f"ETH: {eth.get('change_24h',0):+.1f}% | ${eth.get('price',0):,.0f}",f"Fear/Greed: {fg}","Dual-pool scoring: trend + range","Max risk 2% per trade. Reference only."]}
save_report(today, report, "./reports")
print(f"\nReport saved: {today} | News: {len(news_data)} | Trend: {len(trend_picks)} | Range: {len(range_picks)}")

