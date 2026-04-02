@echo off
echo ========================================
echo BTC Grid Trading System - Startup
echo ========================================

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM 检查Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js is not installed or not in PATH
    pause
    exit /b 1
)

REM 创建虚拟环境（如果不存在）
if not exist "backend\venv" (
    echo Creating Python virtual environment...
    cd backend
    python -m venv venv
    cd ..
)

REM 激活虚拟环境并安装依赖
echo Installing backend dependencies...
cd backend
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
cd ..

REM 复制环境变量文件（如果不存在）
if not exist "backend\.env" (
    echo Creating .env file from template...
    copy backend\.env.example backend\.env
    echo Please edit backend\.env with your Binance API keys!
)

REM 安装前端依赖
echo Installing frontend dependencies...
cd frontend
call npm install --silent
cd ..

REM 复制前端环境变量文件
if not exist "frontend\.env" (
    copy frontend\.env.example frontend\.env
)

echo.
echo ========================================
echo Setup complete!
echo.
echo To start the system:
echo   1. Edit backend\.env with your Binance API keys
echo   2. Run start-backend.bat to start the backend
echo   3. Run start-frontend.bat to start the frontend
echo ========================================

pause
