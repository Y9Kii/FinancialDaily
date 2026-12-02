"""APScheduler daily task: refresh data at 08:00 CST."""
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from .config import load_config
from .fetcher.crypto import fetch_all_data as fc, fetch_current_prices
from .fetcher.stocks import fetch_all_data as fs
from .modules.news import fetch_all_news
from .analysis.screener import run_full_screening
from .cache.store import save_report, save_chart_data
from .analysis.indicators import calc_ema, calc_rsi

scheduler = BackgroundScheduler(timezone="Asia/Shanghai")

def daily_refresh():
    print(f"[{datetime.now()}] Starting daily refresh...")
    config = load_config()
    news_items = fetch_all_news()
    news_data = [{"title":n.title,"source":n.source,"url":n.url,"published":n.published,"summary":n.summary,"category":n.category,"sentiment":n.sentiment} for n in news_items]
    all_crypto = config.coin_list + config.stock_token_list
    crypto_prices = fetch_current_prices(all_crypto)
    crypto_data = fc(all_crypto, config.timeframes)
    stock_data = {}
    try: stock_data = fs(config.stock_list, config.timeframes)
    except Exception as e: print(f"Stock error: {e}")
    picks = run_full_screening(crypto_data, stock_data, crypto_prices, config)
    today = datetime.now().strftime("%Y-%m-%d")
    picks_data = []
    for i, p in enumerate(picks[:10]):
        picks_data.append({"rank":i+1,"symbol":p.symbol,"asset_type":p.asset_type,"price":p.current_price,"change_24h":p.change_24h,"score":p.score,
            "direction":"long" if any("bullish" in s.lower() or "oversold" in s.lower() for s in p.signals) else ("short" if any("bearish" in s.lower() or "overbought" in s.lower() for s in p.signals) else "wait"),
            "rsi":{"1h":p.rsi_1h,"4h":p.rsi_4h,"1d":p.rsi_1d},"ema_alignment":{"4h":p.ema_alignment_4h,"1d":p.ema_alignment_1d},"atr_pct":p.atr_pct,"has_divergence":p.has_divergence,"signals":p.signals,"warnings":p.warnings})
    btc=crypto_prices.get("BTC",{}); eth=crypto_prices.get("ETH",{})
    fear_greed=50; btc_df=crypto_data.get("BTC",{}).get("1d")
    if btc_df is not None and len(btc_df)>=50:
        ma50=btc_df["close"].rolling(50).mean().iloc[-1]
        fear_greed=min(100,max(0,int(50+(btc_df["close"].iloc[-1]/ma50-1)*200)))
    report={"date":today,"meta":{"generated_at":datetime.now().isoformat(),"symbols_analyzed":len(picks),"picks_count":min(10,len(picks))},
        "market_snapshot":{"btc_price":btc.get("price",0),"btc_change_24h":btc.get("change_24h",0),"eth_price":eth.get("price",0),"eth_change_24h":eth.get("change_24h",0),"fear_greed_index":fear_greed},
        "news":news_data,"picks":picks_data,"supplementary":[f"BTC: {btc.get('change_24h',0):+.1f}% ${btc.get('price',0):,.0f}",f"ETH: {eth.get('change_24h',0):+.1f}% ${eth.get('price',0):,.0f}",f"Fear/Greed: {fear_greed}","Control risk: max 2% per trade","Reference only - not financial advice"]}
    save_report(today, report)
    for p in picks[:10]:
        tf_data=crypto_data.get(p.symbol) or stock_data.get(p.symbol)
        if not tf_data: continue
        for tf in ["1d","4h"]:
            df=tf_data.get(tf)
            if df is None: continue
            bars=[{"time":str(idx.date()),"open":float(row["open"]),"high":float(row["high"]),"low":float(row["low"]),"close":float(row["close"])} for idx,row in df.iterrows()]
            ind={}
            if len(df)>=21: ind["ema21"]=[float(v) for v in calc_ema(df,21).dropna().tolist()]
            if len(df)>=55: ind["ema55"]=[float(v) for v in calc_ema(df,55).dropna().tolist()]
            if len(df)>=100: ind["ema100"]=[float(v) for v in calc_ema(df,100).dropna().tolist()]
            if len(df)>=200: ind["ema200"]=[float(v) for v in calc_ema(df,200).dropna().tolist()]
            if len(df)>=14: ind["rsi14"]=[float(v) for v in calc_rsi(df,14).dropna().tolist()]
            save_chart_data(p.symbol,tf,bars,ind,"./reports",today)
    print(f"[{datetime.now()}] Refresh done. {len(picks_data)} picks.")

def start_scheduler():
    scheduler.add_job(daily_refresh,"cron",hour=8,minute=0,id="daily_refresh")
    scheduler.start()
    today=datetime.now().strftime("%Y-%m-%d")
    from .cache.store import load_report
    if load_report(today) is None: daily_refresh()

def stop_scheduler():
    scheduler.shutdown(wait=False)
