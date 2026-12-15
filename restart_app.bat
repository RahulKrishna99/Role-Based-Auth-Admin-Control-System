@echo off
title Restarting Auth App Server
cd /d "%~dp0"

echo Stopping existing Auth App Server on port 5000...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5000 ^| findstr LISTENING') do (
    echo Killing process ID %%a...
    taskkill /F /PID %%a >nul 2>&1
)

taskkill /F /FI "WINDOWTITLE eq Auth App Server*" >nul 2>&1

timeout /t 2 >nul

echo Starting Auth App Server...
start "Auth App Server" cmd /k "python app.py"

timeout /t 2 >nul
start "" http://127.0.0.1:5000

echo Auth App Server restarted successfully!
timeout /t 2 >nul