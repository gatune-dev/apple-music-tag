@echo off
setlocal
set "APIT_DATA_DIR=%~dp0RuntimeData"
set "PYTHONDONTWRITEBYTECODE=1"
set "NOVA_TAG_LOG_DIR=%ProgramData%\Nova Tag\logs"
if not exist "%NOVA_TAG_LOG_DIR%" mkdir "%NOVA_TAG_LOG_DIR%" 2>nul
if not exist "%NOVA_TAG_LOG_DIR%" (
    echo Nova Tag could not create its backup logs folder: "%NOVA_TAG_LOG_DIR%" 1>&2
    exit /b 1
)

rem Use a sortable local timestamp as the first part of every backup filename.
for /f %%I in ('powershell.exe -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss_fff"') do set "NOVA_TAG_STAMP=%%I"
if not defined NOVA_TAG_STAMP (
    echo Nova Tag could not generate a timestamp for its diagnostic backup. 1>&2
    exit /b 1
)
set "NOVA_TAG_LOG=%NOVA_TAG_LOG_DIR%\%NOVA_TAG_STAMP%_Lidarr-Custom-Script.log"
>>"%NOVA_TAG_LOG%" echo([%date% %time%] Nova Tag Lidarr script started.
if errorlevel 1 (
    echo Nova Tag could not write its diagnostic backup: "%NOVA_TAG_LOG%" 1>&2
    exit /b 1
)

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
