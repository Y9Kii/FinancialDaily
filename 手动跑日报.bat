@echo off
cd /d C:\Users\14117\Desktop\FinancialDaily
set PY=C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
echo Generating daily report...
%PY% run_v3_report_no_push.py
echo Done. Opening browser...
start http://localhost:5300
pause
