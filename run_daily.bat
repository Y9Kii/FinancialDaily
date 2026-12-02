@echo off
REM Financial Daily - Auto Runner
set PYTHON=C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
set SCRIPT=C:\Users\14117\Desktop\FinancialDaily\run_daily.py
cd /d C:\Users\14117\Desktop\FinancialDaily
echo [%date% %time%] Financial Daily auto-run starting...
"%PYTHON%" "%SCRIPT%" --push
echo [%date% %time%] Complete.
