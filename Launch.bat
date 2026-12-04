@echo off
setlocal
title BG nukeR
color 0A
cd /d "%~dp0"
py -3.13 -u "%~dp0ENGINE\nuker.py" %*
if errorlevel 1 pause
