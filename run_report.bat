@echo off
cd /d C:\Users\14117\Desktop\FinancialDaily\01 正式应用\financial-daily
set PY=C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
echo Generating daily report...
%PY% run_daily_report.py
echo Done. Opening browser...
start http://localhost:5300
pause
