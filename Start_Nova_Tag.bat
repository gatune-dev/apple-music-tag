@echo off
setlocal

title Nova Tag

rem Always run from the folder containing this batch file.
pushd "%~dp0"

set "UV=%APPDATA%\Python\Python313\Scripts\uv.exe"
set "PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"

if not exist "%UV%" (
    echo ERROR: uv.exe was not found:
    echo "%UV%"
    echo.
    pause
    popd
    exit /b 1
)

if not exist "%PYTHON%" (
    echo ERROR: Python 3.13 was not found:
    echo "%PYTHON%"
    echo.
    pause
    popd
    exit /b 1
)

echo Starting Nova Tag with Python 3.13...
echo.

"%UV%" run --python "%PYTHON%" --locked python -c "from apit.gui import main; main()"

if errorlevel 1 (
    echo.
    echo Nova Tag exited with an error. Please copy the message above.
    pause
)

popd
endlocal
