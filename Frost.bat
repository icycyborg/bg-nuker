@echo off
setlocal
cd /d "%~dp0"
if not exist "FROST_INPUT" mkdir "FROST_INPUT"
if not exist "FROST_OUTPUT" mkdir "FROST_OUTPUT"
if "%~1"=="" start "" explorer.exe "%~dp0FROST_INPUT"
py -3.13 "%~dp0ENGINE\frost.py" %*
set "RESULT=%ERRORLEVEL%"
start "" explorer.exe "%~dp0FROST_OUTPUT"
pause
exit /b %RESULT%
