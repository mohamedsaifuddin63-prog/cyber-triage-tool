@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.15 -m venv .venv || goto :end
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :end
".venv\Scripts\python.exe" -m pytest -v > test-results.txt 2>&1
type test-results.txt
echo.
echo Results saved to test-results.txt
:end
pause
