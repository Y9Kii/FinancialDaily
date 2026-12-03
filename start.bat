@echo off
chcp 65001 >nul
cd /d C:\Users\14117\Desktop\FinancialDaily\01 正式应用\financial-daily

set PY=C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe

echo === Checking dependencies ===
%PY% -m pip install uvicorn fastapi --quiet 2>nul
echo OK

echo === Starting backend (port 8766) ===
start "FinancialDaily-Backend" %PY% -m uvicorn backend.main:app --host 127.0.0.1 --port 8766

echo === Starting frontend (port 5300) ===
cd frontend
start "FinancialDaily-Frontend" .\node_modules\.bin\vite.cmd --host 0.0.0.0 --port 5300

timeout /t 4 >nul

echo === Opening browser ===
start http://localhost:5300

echo Done. Backend: http://localhost:8766 | Frontend: http://localhost:5300
