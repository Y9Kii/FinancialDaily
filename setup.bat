@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === Financial Daily 环境安装 ===
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [!] 未找到 python。请先安装 Python 3.10 或更高版本，并加入 PATH。
    pause
    exit /b 1
)

python --version

echo.
echo [1/3] 创建虚拟环境 .venv ...
python -m venv .venv
if errorlevel 1 (
    echo [!] 创建失败
    pause
    exit /b 1
)

echo [2/3] 升级 pip ...
".venv\Scripts\python.exe" -m pip install -U pip --disable-pip-version-check

echo [3/3] 安装依赖 ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt --disable-pip-version-check
if errorlevel 1 (
    echo [!] 依赖安装失败，请检查网络
    pause
    exit /b 1
)

echo.
echo [OK] 环境就绪。双击 start.bat 启动。
pause
