@echo off
chcp 65001 >nul
rem ThermoFlow-EDU 2.0 - precision mode (browser UI + local Python 2D solver)
cd /d "%~dp0Application"
set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" ( where python >nul 2>nul && set PY=python )
if "%PY%"=="" (
  echo Python 3.10 or later is required: https://www.python.org/downloads/
  echo Browser-only mode is still available: Start_Simulator.bat
  pause
  exit /b 1
)
%PY% -c "import numpy, scipy" 2>nul || (
  echo Installing numpy / scipy for the precision solver ...
  %PY% -m pip install --user -r requirements.txt
)
echo Starting ThermoFlow-EDU 2.0 precision mode at http://127.0.0.1:8765/  (close this window to stop)
%PY% server.py --port 8765
pause
