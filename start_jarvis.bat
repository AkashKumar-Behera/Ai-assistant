@echo off
title Launching MARK XXXIX-OR...
cd /d "%~dp0"
echo Starting AI Assistant...
".\venv\Scripts\python.exe" main.py
if %errorlevel% neq 0 (
    echo.
    echo AI Assistant exited with an error. Press any key to close...
    pause > nul
)
