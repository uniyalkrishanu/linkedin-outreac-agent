@echo off
setlocal enabledelayedexpansion
title LinkedIn Outreach Agent
mode con: cols=60 lines=40
color 0F

set AI_PROVIDER=ollama
set AI_MODEL=llama3.1
goto check_setup

:check_setup
if exist ".setup_done" goto ready

:check_python
cls
echo.
echo   [1/4] Checking Python...
python --version
if %errorlevel% NEQ 0 (
    echo   ERROR: Python not found! Please install it.
    pause
    exit /b 1
)
timeout /t 2 >nul

:check_ollama
if "!AI_PROVIDER!"=="openai" goto install_libs
cls
echo.
echo   [2/4] Checking Ollama...
ollama --version >nul 2>&1
if %errorlevel% NEQ 0 (
    echo   ERROR: Ollama not found!
    echo   Please install it from https://ollama.com/download
    start https://ollama.com/download
    pause
    exit /b 1
)
echo   Starting Ollama service...
start "" /b ollama serve >nul 2>&1
echo   Waiting for service to warm up...
timeout /t 5 >nul

:check_model
cls
echo.
echo   [3/4] Checking AI model (llama3.1)...
echo   (This might take a moment)
echo.
ollama list | findstr /i "llama3.1" >nul
if %errorlevel% NEQ 0 (
    echo   Model 'llama3.1' not found. Pulling now...
    ollama pull llama3.1
) else (
    echo   Model 'llama3.1' is ready!
)
timeout /t 2 >nul

:install_libs
cls
echo.
echo   [4/4] Installing Python libraries...
REM Install all project dependencies (including pdfplumber) from requirements.txt
python -m pip install -r requirements.txt -q
if %errorlevel% NEQ 0 (
    echo   ERROR: Failed to install libraries.
    pause
    exit /b 1
)
echo. > .setup_done
echo   Libraries ready!
timeout /t 2 >nul

:ready
cls
echo.
echo   ----------------------------------------
echo       READY TO LAUNCH
echo   ----------------------------------------
echo.
echo   ACTIVE AI: !AI_PROVIDER!
echo   URL:       http://localhost:8501
echo.
echo   If the app doesn't open, press Ctrl+C here.
echo   ----------------------------------------
echo.

:: Service check
if "!AI_PROVIDER!"=="ollama" (
    start "" /b ollama serve >nul 2>&1
)

timeout /t 3 >nul
start http://localhost:8501

:: Reliable launch
python -m streamlit run app.py --server.port=8501 --server.headless=true

if %errorlevel% NEQ 0 (
    echo.
    echo   ERROR: The app failed to start.
    echo   Check the messages above for clues.
    pause
)

echo.
echo   App stopped.
pause
