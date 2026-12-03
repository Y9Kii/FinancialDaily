@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

"%PY%" -c "import pandas" 2>nul
if errorlevel 1 (
    echo [!] 依赖未安装，请先双击 setup.bat
    pause
    exit /b 1
)

echo === Starting backend (port 8766) ===
start "FinancialDaily-Backend" /d "%~dp0" "%PY%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8766

echo === Starting frontend (port 5300) ===
start "FinancialDaily-Frontend" /d "%~dp0frontend" node_modules\.bin\vite.cmd --host 127.0.0.1 --port 5300

timeout /t 4 >nul

echo === Opening browser ===
start http://localhost:5300

echo.
echo Backend: http://localhost:8766
echo Frontend: http://localhost:5300
