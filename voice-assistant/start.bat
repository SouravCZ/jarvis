@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\pythonw.exe" (
    echo Virtual environment not found at ".venv\Scripts\pythonw.exe".
    echo Please create it and install requirements.txt first.
    pause
    exit /b 1
)

start "" ".venv\Scripts\pythonw.exe" main.py
