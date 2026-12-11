@echo off
cd /d %~dp0releases\v1.0.1
title BCG gRPC Server (v1.0.1)

set PYEXE=D:\miniconda3\envs\py_v_3_11\python.exe

echo ============================================
echo  BCG HRV gRPC Server
echo  Address: 127.0.0.1:50051
echo  Close this window = stop the server
echo  (Test scripts auto-start the server, so usually
echo   there is no need to run this script manually)
echo ============================================
echo.

rem ---- Check 1: Python exists ----
if not exist "%PYEXE%" (
    echo [ERROR] Python not found: %PYEXE%
    echo Please make sure conda env "py_v_3_11" exists,
    echo or edit the PYEXE path at the top of this script.
    pause
    exit /b 1
)

rem ---- Check 2: port already in use (server may already be running) ----
netstat -ano | findstr /C:"127.0.0.1:50051" | findstr LISTENING >nul
if %errorlevel%==0 (
    echo [INFO] 127.0.0.1:50051 is already LISTENING.
    echo The server is probably already running, no need to start again.
    pause
    exit /b 0
)

rem ---- Start server (blocking; Ctrl+C or close window to stop) ----
"%PYEXE%" server.py --addr 127.0.0.1:50051
echo.
echo Server exited, exit code = %errorlevel%
pause
