@echo off
setlocal
cd /d "%~dp0"
title ASTHA Healthcare Server (http://127.0.0.1:5000)

echo ======================================================================
echo  ASTHA - APEX AI-POWERED INTEGRATED HEALTHCARE PLATFORM (SIH 2026)
echo  120+ UP Hospitals  ^|  AI Report Analyzer  ^|  Ambulance Fallback
echo ======================================================================

REM Check if server is already running on port 5000
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/api/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if %errorlevel%==0 (
    echo Server is ALREADY running on http://127.0.0.1:5000/
    echo Opening Command Dashboard in your browser...
    start "" "http://127.0.0.1:5000/pages/dashboard.html"
    exit /b 0
)

REM Find Python executable
set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if not defined PY_CMD (
    where py >nul 2>nul && set "PY_CMD=py"
)
if not defined PY_CMD (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Ensure required packages exist
%PY_CMD% -c "import flask, pymupdf" >nul 2>nul
if errorlevel 1 (
    echo Installing required Python packages (Flask, Werkzeug, PyMuPDF)...
    %PY_CMD% -m pip install -r requirements.txt
)

echo.
echo Starting ASTHA backend on http://127.0.0.1:5000 ...
echo Keep this window open while using the website (or close to stop).
echo.
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5000/pages/dashboard.html"
%PY_CMD% app.py
echo.
echo [Server stopped.]
pause
