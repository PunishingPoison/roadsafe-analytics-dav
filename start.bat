@echo off
setlocal enabledelayedexpansion
title RoadSafe Analytics Launcher

echo ============================================================
echo   RoadSafe Analytics - Local DAV Platform Startup
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd frontend
    call npm install
    popd
)

echo [INFO] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "RoadSafe Backend (FastAPI)" cmd /k "cd /d %~dp0backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

echo [INFO] Starting Next.js frontend on http://localhost:3000 ...
start "RoadSafe Frontend (Next.js)" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ============================================================
echo   RoadSafe Analytics is starting:
echo   - Frontend Dashboard : http://localhost:3000
echo   - Backend API Docs   : http://127.0.0.1:8000/docs
echo ============================================================
echo.
pause
