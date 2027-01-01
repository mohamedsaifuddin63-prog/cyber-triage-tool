@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating the app environment with Python 3.15...
  py -3.15 -m venv .venv
  if errorlevel 1 goto setup_failed
)

".venv\Scripts\python.exe" -c "import PySide6, reportlab" >nul 2>&1
if errorlevel 1 (
  echo Installing app dependencies. This may take a few minutes...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto setup_failed
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Create Desktop Shortcut.ps1"
if errorlevel 1 pause
endlocal
exit /b

:setup_failed
echo.
echo Setup did not finish. Make sure Python 3.15 is installed and available with the py launcher.
echo Check your internet connection, then double-click this installer again.
pause
exit /b 1
