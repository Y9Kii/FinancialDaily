@echo off
REM Financial Daily - 快速运行脚本
REM 用法: run.bat [--push] [--no-stocks] [--no-crypto] [--text-only]

set PYTHON=C:\Users\14117\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe
set SCRIPT=%~dp0main.py

cd /d "%~dp0"

echo.
echo ================================================
echo   Financial Daily - 虚拟货币市场日报系统
echo   %date% %time%
echo ================================================
echo.

"%PYTHON%" "%SCRIPT%" %*

echo.
echo 按任意键退出...
pause >nul
