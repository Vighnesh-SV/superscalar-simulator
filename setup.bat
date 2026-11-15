@echo off
setlocal
set "ROOT=%~dp0"
set "PY=%ROOT%backend\.venv\Scripts\python.exe"

where py >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 or newer is required. Install Python and enable the Windows py launcher.
  exit /b 1
)
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo The selected Python version is older than 3.10. Install Python 3.10 or newer.
  exit /b 1
)
if not exist "%PY%" py -3 -m venv "%ROOT%backend\.venv"
if errorlevel 1 (
  echo Could not create the project virtual environment.
  exit /b 1
)
"%PY%" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo The project virtual environment uses Python older than 3.10. Remove backend\.venv and rerun setup.bat.
  exit /b 1
)
"%PY%" -m pip install -r "%ROOT%backend\requirements.txt"
if errorlevel 1 (
  echo Dependency installation failed. Check your network connection and try setup.bat again.
  exit /b 1
)
echo Setup complete. Run run.bat to start the simulator.
exit /b 0
