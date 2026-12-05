@echo off
cd /d "%~dp0"
start "" http://localhost:8765
python server.py
if errorlevel 1 pause
