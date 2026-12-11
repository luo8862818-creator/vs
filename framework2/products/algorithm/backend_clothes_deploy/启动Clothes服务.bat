@echo off
REM Start Calorie gRPC server
cd /d "%~dp0releases\v1.2.37\python"
"D:\miniconda3\envs\py_v_3_11\python.exe" server.py --host 0.0.0.0 --port 50051 --workers 10
pause
