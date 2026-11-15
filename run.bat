@echo off
setlocal
set "ROOT=%~dp0"
set "PY=%ROOT%backend\.venv\Scripts\python.exe"

if not exist "%PY%" call "%ROOT%setup.bat"
if errorlevel 1 exit /b 1
"%PY%" -c "import fastapi, uvicorn, sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 call "%ROOT%setup.bat"
if errorlevel 1 exit /b 1

rem Keep Uvicorn in the foreground so Ctrl+C reaches the server process.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "$limit=[DateTime]::UtcNow.AddSeconds(25); while([DateTime]::UtcNow -lt $limit) { try { Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 1 | Out-Null; Start-Process 'http://127.0.0.1:8000'; exit 0 } catch { Start-Sleep -Milliseconds 500 } }"
echo Simulator is starting at http://127.0.0.1:8000. Press Ctrl+C to stop it.
"%PY%" -m uvicorn app:app --app-dir "%ROOT%backend" --host 127.0.0.1 --port 8000
echo Simulator backend stopped.
