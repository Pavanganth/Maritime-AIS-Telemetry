@echo off
title Maritime AIS Telemetry & Dark Fleet Detection Engine
cls

echo =====================================================================
echo    MARITIME AIS TELEMETRY & DARK FLEET DETECTION ENGINE
echo =====================================================================
echo.

:: Detect Python executable
set "PYTHON_EXE=python"
where python >nul 2>nul
if %errorlevel% neq 0 (
    if exist "C:\Users\PAVAN\AppData\Local\Programs\Python\Python312\python.exe" (
        set "PYTHON_EXE=C:\Users\PAVAN\AppData\Local\Programs\Python\Python312\python.exe"
    )
) else (
    if exist "C:\Users\PAVAN\AppData\Local\Programs\Python\Python312\python.exe" (
        set "PYTHON_EXE=C:\Users\PAVAN\AppData\Local\Programs\Python\Python312\python.exe"
    )
)

echo [*] Using Python: %PYTHON_EXE%
echo.

:: 1. Check data file
if not exist "data\raw_ais_telemetry.csv" (
    echo [*] Generating synthetic AIS telemetry dataset...
    "%PYTHON_EXE%" generate_ais_data.py
    if %errorlevel% neq 0 (
        echo [!] Failed to generate AIS data.
        pause
        exit /b 1
    )
) else (
    echo [+] AIS telemetry dataset found in data\raw_ais_telemetry.csv
)

echo.
echo [*] Running Anomaly Detection Benchmarks...
"%PYTHON_EXE%" test_engine.py
if %errorlevel% neq 0 (
    echo [!] Detection test had issues, continuing to launch UI...
)

echo.
echo =====================================================================
echo    LAUNCHING TACTICAL STREAMLIT + DECK.GL DASHBOARD
echo    Opening http://localhost:8501
echo =====================================================================
echo.

"%PYTHON_EXE%" -m streamlit run app.py --server.port 8501

pause
