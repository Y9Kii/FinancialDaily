"""每日定时任务：每天 08:00 生成当日日报。

只做一件事——调用唯一入口 ``run_daily_report.py``，不在调度器里复制业务逻辑。
当前 ``backend/main.py`` 未启用本模块；如需启用，在 lifespan 中调用 ``start_scheduler()``。
"""
import logging
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "run_daily_report.py"

log = logging.getLogger(__name__)
scheduler = BackgroundScheduler(timezone="Asia/Shanghai")


def daily_refresh() -> None:
    """以子进程方式运行日报，避免阻塞调度线程。"""
    log.info("开始生成日报 %s", datetime.now().isoformat(timespec="seconds"))
    result = subprocess.run(
        [sys.executable, str(ENTRY)],
        cwd=str(ROOT),
        capture_output=False,
    )
    if result.returncode != 0:
        log.error("日报生成失败，退出码 %s", result.returncode)
    else:
        log.info("日报生成完成")


def start_scheduler() -> None:
    scheduler.add_job(
        daily_refresh,
        "cron",
        hour=8,
        minute=0,
        id="daily_refresh",
        replace_existing=True,
    )
    scheduler.start()
    log.info("调度已启动：每天 08:00（Asia/Shanghai）")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
