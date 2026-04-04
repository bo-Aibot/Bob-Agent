@echo off
REM Local Agent Windows Runner
REM 双击运行或拖拽文件夹到此处

cd /d "%~dp0"

echo =====================================
echo   Local Agent - Python Version
echo =====================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python
    echo 请先安装 Python: https://python.org
    pause
    exit /b 1
)

REM 检查依赖
pip show httpx >nul 2>&1
if errorlevel 1 (
    echo [安装依赖] 首次运行，正在安装...
    pip install -r requirements.txt
)

REM 运行
if "%1"=="" (
    python main.py chat
) else (
    python main.py %*
)

pause
