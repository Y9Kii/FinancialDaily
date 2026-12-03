"""FastAPI route handlers."""
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from ..cache.store import load_report, load_chart_data

router = APIRouter(prefix="/api")

# 报告目录（相对后端文件定位，避免依赖启动时的工作目录）
REPORTS_DIR = Path(__file__).resolve().parents[2] / "reports"


def _latest_report_date() -> str | None:
    """返回 reports/ 下最近一份有 report.json 的日期；没有则 None。"""
    if not REPORTS_DIR.is_dir():
        return None
    for entry in sorted(REPORTS_DIR.iterdir(), reverse=True):
        if entry.is_dir() and (entry / "report.json").exists():
            return entry.name
    return None


@router.get("/status")
async def api_status():
    """今日是否已生成；未生成时附带最近一份报告的日期，供前端降级展示。"""
    today = datetime.now().strftime("%Y-%m-%d")
    report = load_report(today)

    if report:
        meta = report.get("meta", {})
        next_day = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        return {
            "date": today,
            "generated": True,
            "report_date": today,
            "stale": False,
            "generated_at": meta.get("generated_at", ""),
            "symbols_analyzed": meta.get("symbols_analyzed", 0),
            "picks_count": len(report.get("picks", [])),
            "next_update": f"{next_day}T08:00:00+08:00",
        }

    latest = _latest_report_date()
    if latest:
        meta = (load_report(latest) or {}).get("meta", {})
        return {
            "date": today,
            "generated": False,
            "report_date": latest,
            "stale": True,
            "generated_at": meta.get("generated_at", ""),
            "symbols_analyzed": meta.get("symbols_analyzed", 0),
            "picks_count": meta.get("picks_count", 0),
            "next_update": f"{today}T08:00:00+08:00",
        }

    return {"date": today, "generated": False, "report_date": None, "stale": True}


@router.get("/report")
async def api_report(date: str = Query(default=None)):
    """指定日期取报告；不指定时优先今天，今天没有则回退到最近一份。"""
    if date is None:
        today = datetime.now().strftime("%Y-%m-%d")
        report = load_report(today)
        if report:
            return report

        date = _latest_report_date()
        if date is None:
            raise HTTPException(
                status_code=404,
                detail="暂无任何报告，请先运行 python run_daily_report.py",
            )

    report = load_report(date)
    if not report:
        raise HTTPException(status_code=404, detail=f"No report for {date}")
    return report


@router.get("/chart/{symbol}")
async def api_chart(symbol: str, tf: str = Query(default="1d", alias="tf"), date: str = Query(default=None)):
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    data = load_chart_data(symbol, tf, "./reports", date)
    if not data:
        raise HTTPException(status_code=404, detail=f"No chart data for {symbol}/{tf}")
    return data


@router.get("/news")
async def api_news(date: str = Query(default=None), category: str = Query(default=None)):
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    report = load_report(date)
    if not report:
        raise HTTPException(status_code=404, detail=f"No report for {date}")
    news = report.get("news", [])
    if category:
        news = [n for n in news if n.get("category") == category]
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
