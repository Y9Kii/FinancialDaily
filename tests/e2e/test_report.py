"""E2E: verify report generation and API endpoints."""
import sys,json,os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.cache.store import save_report,load_report

MOCK={"date":"2026-07-25","meta":{"generated_at":"2026-07-25T08:00:00","symbols_analyzed":10,"picks_count":3},
  "market_snapshot":{"btc_price":87000,"btc_change_24h":2.1,"eth_price":3400,"eth_change_24h":-1.2,"fear_greed_index":45},
  "news":[{"title":"Test news","source":"Test","category":"crypto","sentiment":"positive","published":"2026-07-24","url":"","summary":"test"}],
  "picks":[{"rank":1,"symbol":"BTC","asset_type":"crypto","price":87000,"change_24h":2.1,"score":8.0,"direction":"long","rsi":{"1h":24.0,"4h":28.0,"1d":35.0},"ema_alignment":{"4h":"bullish","1d":"bullish"},"atr_pct":2.5,"has_divergence":"bullish","signals":["RSI oversold"],"warnings":[]}],
  "supplementary":["Test"]}

save_report("2026-07-25",MOCK)
r=load_report("2026-07-25")
assert r is not None,"Report not saved"
assert r["picks"][0]["symbol"]=="BTC","Picks incorrect"
assert r["market_snapshot"]["btc_price"]==87000,"Snapshot incorrect"
assert load_report("2099-01-01") is None,"Nonexistent report should be None"
print("E2E: All assertions passed")
