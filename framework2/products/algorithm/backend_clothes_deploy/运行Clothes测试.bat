@echo off
REM Run all tests + Allure report
setlocal
cd /d "%~dp0"

set PY=D:\miniconda3\envs\py_v_3_11\python.exe
if not exist "%PY%" set PY=python

echo [1/2] Clean old results...
if exist report\allure-results rmdir /s /q report\allure-results

echo [2/2] Run all tests...
"%PY%" -m pytest tests/ --alluredir=report\allure-results
if errorlevel 1 echo [!] Some tests failed, still opening report...

echo Opening Allure report...
call allure serve report\allure-results
pause
