@echo off
setlocal
title Stuck in Time - Monitor connection check
chcp 65001 >nul
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 "%~dp0work\display_watch.py" --check
pause
