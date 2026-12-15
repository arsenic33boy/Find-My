@echo off
setlocal
cd /d "%~dp0backend"
.venv\Scripts\python.exe -m pytest -v
set "result=%errorlevel%"
cd /d "%~dp0code\userStoryTest\FunctionTest"
node --test
if errorlevel 1 set "result=1"
cd /d "%~dp0backend"
if exist "node_modules\playwright-core" (
    .venv\Scripts\python.exe check_browser.py
    if errorlevel 1 set "result=1"
) else (
    echo Browser check skipped. Run npm ci in backend to enable it.
)
exit /b %result%
