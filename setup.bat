@echo off
setlocal
set "ROOT=%~dp0"
set "PY=%ROOT%backend\.venv\Scripts\python.exe"
set "BASE="

rem Find Python 3.10 or newer: the py launcher, python on PATH, then the default install folders.
call :try py -3
if not defined BASE call :try python
if not defined BASE for /d %%D in ("%LocalAppData%\Programs\Python\Python3*" "%ProgramFiles%\Python3*") do if not defined BASE if exist "%%~D\python.exe" call :try "%%~D\python.exe"
if not defined BASE (
  echo Python 3.10 or newer was not found. Install it from https://www.python.org/downloads/ and rerun setup.bat.
  exit /b 1
)

if not exist "%PY%" %BASE% -m venv "%ROOT%backend\.venv"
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

:try
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set BASE=%*
exit /b 0
