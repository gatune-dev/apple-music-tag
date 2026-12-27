@echo off
setlocal
set "APIT_DATA_DIR=%~dp0RuntimeData"
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
".venv\Scripts\python.exe" -m apit.lidarr_integration
exit /b %errorlevel%
