@echo off
title Auth App Server
cd /d "%~dp0"

echo Checking and installing required packages...
python -m pip install flask openpyxl --quiet

echo Starting server and opening browser...
start "" http://127.0.0.1:5000
python app.py

pause