@echo off
setlocal
set "APIT_DATA_DIR=%~dp0RuntimeData"
set "PYTHONDONTWRITEBYTECODE=1"

rem Prefer a log beside the managed script, then fall back to shared ProgramData.
set "NOVA_TAG_LOG=%~dp0Lidarr-Custom-Script.log"
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Nova Tag Lidarr script started. 2>nul
if errorlevel 1 goto use_shared_log
goto log_ready

:use_shared_log
set "NOVA_TAG_LOG=%ProgramData%\Nova Tag\Logs\Lidarr-Custom-Script.log"
if not exist "%ProgramData%\Nova Tag\Logs" mkdir "%ProgramData%\Nova Tag\Logs" 2>nul
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Nova Tag Lidarr script started using shared log fallback. 2>nul
if errorlevel 1 (
    echo Nova Tag could not create a diagnostic log beside the script or in "%ProgramData%\Nova Tag\Logs". 1>&2
    exit /b 1
)

:log_ready
cd /d "%~dp0"
if errorlevel 1 (
    >>"%NOVA_TAG_LOG%" echo([%date% %time%] ERROR: Could not change to installation folder "%~dp0".
    exit /b 1
)
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Runtime data directory: "%APIT_DATA_DIR%"
".venv\Scripts\python.exe" -u -m apit.lidarr_integration >>"%NOVA_TAG_LOG%" 2>&1
set "NOVA_TAG_EXIT=%ERRORLEVEL%"
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Nova Tag Lidarr script finished with exit code %NOVA_TAG_EXIT%.
exit /b %NOVA_TAG_EXIT%
