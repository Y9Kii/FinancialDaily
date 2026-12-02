"""FastAPI route handlers."""
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query
from ..cache.store import load_report, load_chart_data

router = APIRouter(prefix="/api")

@router.get("/status")
async def api_status():
    today = datetime.now().strftime("%Y-%m-%d"); report = load_report(today)
    if report:
        meta = report.get("meta", {}); next_day = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        return {"date": today, "generated": True, "generated_at": meta.get("generated_at", ""),
                "symbols_analyzed": meta.get("symbols_analyzed", 0), "picks_count": len(report.get("picks", [])),
                "next_update": f"{next_day}T08:00:00+08:00"}
    return {"date": today, "generated": False}

@router.get("/report")
async def api_report(date: str = Query(default=None)):
    if date is None: date = datetime.now().strftime("%Y-%m-%d")
    report = load_report(date)
    if not report: raise HTTPException(status_code=404, detail=f"No report for {date}")
    return report

@router.get("/chart/{symbol}")
async def api_chart(symbol: str, tf: str = Query(default="1d", alias="tf"), date: str = Query(default=None)):
    if date is None: date = datetime.now().strftime("%Y-%m-%d")
    data = load_chart_data(symbol, tf, "./reports", date)
    if not data: raise HTTPException(status_code=404, detail=f"No chart data for {symbol}/{tf}")
    return data

@router.get("/news")
async def api_news(date: str = Query(default=None), category: str = Query(default=None)):
    if date is None: date = datetime.now().strftime("%Y-%m-%d")
    report = load_report(date)
    if not report: raise HTTPException(status_code=404, detail=f"No report for {date}")
    news = report.get("news", [])
    if category: news = [n for n in news if n.get("category") == category]
    return {"news": news, "total": len(news)}

@router.get("/news/live")
async def api_news_live(
    top_n: int = Query(default=10, ge=5, le=30),
    category: str = Query(default=None),
    force: bool = Query(default=False),
):
    """Live news fetch: triggers full pipeline (sources -> AI -> rank).

    Caches results for 5 minutes. Use ?force=true to bypass cache.
    """
    from ..modules.news import fetch_all_news
    from ..modules.news.cache import get as cache_get, set as cache_set

    if not force:
        cached = cache_get(top_n, category)
        if cached is not None:
            return {"news": cached, "total": len(cached), "cached": True}

    items = fetch_all_news(top_n=top_n)
    news = [item.to_dict() for item in items]
    if category:
        news = [n for n in news if n.get("category") == category]
    cache_set(top_n, news, category)
    return {"news": news, "total": len(news), "cached": False}
