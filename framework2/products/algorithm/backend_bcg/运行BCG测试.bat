@echo off
cd /d %~dp0
title BCG Tests

set PYEXE=D:\miniconda3\envs\py_v_3_11\python.exe

echo ============================================
echo  BCG gRPC API Tests
echo  Scope: tests/test_business/ (YAML zero-code cases)
echo  The server will be auto-started if not running
echo ============================================
echo.

rem ---- Check: Python exists ----
if not exist "%PYEXE%" (
    echo [ERROR] Python not found: %PYEXE%
    echo Please make sure conda env "py_v_3_11" exists,
    echo or edit the PYEXE path at the top of this script.
    pause
    exit /b 1
)

"%PYEXE%" -m pytest tests/ -v --alluredir=report/allure-results --clean-alluredir
set TEST_RC=%errorlevel%

echo.
if %TEST_RC%==0 (
    echo [RESULT] All tests PASSED
) else (
    echo [RESULT] Some tests FAILED, exit code = %TEST_RC%
    echo Scroll up to see FAILED details
)

echo.
echo ============================================
echo  Generating Allure report...
echo ============================================
call allure generate report/allure-results -o report/allure-report --clean
if %errorlevel%==0 (
    echo [OK] Report generated: report\allure-report\
    echo Opening report in browser... (close this window to stop the local server)
    call allure open report/allure-report
) else (
    echo [WARN] allure CLI not found or failed. Raw results kept in report\allure-results\
    echo You can run: allure serve report/allure-results
)
pause
