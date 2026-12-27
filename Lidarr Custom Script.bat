@echo off
setlocal
set "APIT_DATA_DIR=%~dp0RuntimeData"
set "PYTHONDONTWRITEBYTECODE=1"
cd /d "%~dp0"
if errorlevel 1 exit /b 1

rem Keep Lidarr's stdout/stderr in a user-readable diagnostic file beside this script.
set "NOVA_TAG_LOG=%~dp0Lidarr-Custom-Script.log"
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Nova Tag Lidarr script started.
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Runtime data directory: "%APIT_DATA_DIR%"
".venv\Scripts\python.exe" -u -m apit.lidarr_integration >>"%NOVA_TAG_LOG%" 2>&1
set "NOVA_TAG_EXIT=%ERRORLEVEL%"
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Nova Tag Lidarr script finished with exit code %NOVA_TAG_EXIT%.
exit /b %NOVA_TAG_EXIT%
