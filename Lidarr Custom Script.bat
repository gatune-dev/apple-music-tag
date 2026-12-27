@echo off
setlocal

rem This script only asks Task Scheduler to wake Nova Tag in the logged-in user session.
rem Album discovery, tagging checks and processing are performed by Nova Tag itself.
schtasks.exe /run /tn "\NovaTagProcessLidarrImport" >nul 2>&1
if errorlevel 1 (
    echo Nova Tag could not be started. Its scheduled wake-up task is missing or unavailable. 1>&2
    exit /b 1
)
echo Nova Tag wake-up request sent to the interactive user session.
exit /b 0
