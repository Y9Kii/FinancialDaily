@echo off
REM Financial Daily - 开机自启：生成日报并启动前后端
chcp 65001 >nul
cd /d "%~dp0"

set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

"%PY%" -c "import pandas" 2>nul
if errorlevel 1 exit /b 0

echo [%date% %time%] Financial Daily starting...

"%PY%" run_daily_report.py 2>&1

start /min "FinancialDaily-Backend" /d "%~dp0" "%PY%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
timeout /t 3 /nobreak >nul

start /min "FinancialDaily-Frontend" /d "%~dp0frontend" node_modules\.bin\vite.cmd --host 127.0.0.1 --port 5300
timeout /t 3 /nobreak >nul

start http://localhost:5300
