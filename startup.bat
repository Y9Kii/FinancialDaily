@echo off
REM Financial Daily - Startup Script
REM Runs at login: generates report, starts servers, opens browser

set DEST=C:\Users\14117\Desktop\FinancialDaily\01 正式应用\financial-daily
set PYTHON=C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe

cd /d %DEST%

echo [%date% %time%] Starting Financial Daily...

REM 1. Generate today's report
echo Generating report...
"%PYTHON%" run_daily_report.py 2>&1

REM 2. Start backend server
echo Starting backend...
start /min "" "%PYTHON%" -m uvicorn backend.main:app --host 0.0.0.0 --port 8766

REM 3. Wait for backend
timeout /t 3 /nobreak >nul

REM 4. Start frontend
echo Starting frontend...
start /min cmd /c "cd /d %DEST%\frontend && npx vite --host 0.0.0.0 --port 5300"

REM 5. Wait for frontend
timeout /t 3 /nobreak >nul

REM 6. Open browser
echo Opening browser...
start http://localhost:5300

echo [%date% %time%] Financial Daily ready.
