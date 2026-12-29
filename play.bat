@echo off
rem Monkey Family United: The Moon Banana Quest launcher for Windows.
rem Works from any directory: %~dp0 is the folder this script lives in.
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 play.py %*
    goto :eof
)

where python >nul 2>nul
if %errorlevel%==0 (
    python play.py %*
    goto :eof
)

echo [MonkeyGame] Python not found. Install Python 3 from https://www.python.org/downloads/
echo Make sure to check "Add Python to PATH" during installation.
pause
exit /b 1