@echo off
title Maritime AIS Telemetry & Sovereign Sea Border Engine (Big Data Edition)
echo ===============================================================================
echo  MARITIME AIS TELEMETRY & SOVEREIGN SEA BORDER ENGINE (BIG DATA EDITION)
echo  Powered by DuckDB Vectorized Columnar Storage, Apache Parquet & Uber H3
echo ===============================================================================
echo.

set PYTHON_EXE=C:\Users\PAVAN\AppData\Local\Programs\Python\Python312\python.exe

if not exist "%PYTHON_EXE%" (
    set PYTHON_EXE=python
)

echo [*] Checking Parquet Dataset...
if not exist "maritime_engine\data\ais_telemetry.parquet" (
    echo [*] Generating authentic synthetic AIS telemetry into Parquet...
    "%PYTHON_EXE%" maritime_engine\backend\test_data_generator.py
)

echo [*] Launching FastAPI Big Data Server on http://127.0.0.1:8000...
start "" http://127.0.0.1:8000
"%PYTHON_EXE%" -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --app-dir maritime_engine

pause
