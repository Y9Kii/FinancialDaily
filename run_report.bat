@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

echo Generating daily report...
"%PY%" run_daily_report.py
echo.
echo Done. Opening http://localhost:5300
start http://localhost:5300
pause
