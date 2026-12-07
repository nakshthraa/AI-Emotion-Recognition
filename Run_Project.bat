
@echo off
title AI Emotion Recognition System

cd /d "%~dp0"

echo ========================================
echo     AI EMOTION RECOGNITION SYSTEM
echo ========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found.
    echo Please check the .venv folder.
    pause
    exit /b 1
)

echo Starting application...
echo.

".venv\Scripts\python.exe" app.py

if errorlevel 1 (
    echo.
    echo Application closed with an error.
    pause
)
