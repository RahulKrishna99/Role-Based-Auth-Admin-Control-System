@echo off
title Stop Auth App Server
echo Stopping Auth App Server on port 5000...

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5000 ^| findstr LISTENING') do (
    echo Killing process ID %%a...
    taskkill /F /PID %%a >nul 2>&1
)

taskkill /F /FI "WINDOWTITLE eq Auth App Server*" >nul 2>&1

echo Auth App Server stopped successfully!
timeout /t 3 >nul