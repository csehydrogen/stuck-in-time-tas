@echo off
setlocal
title Stuck in Time - Virtual display recording test
pushd "%~dp0work"
echo Tutorial and six loops on the 2560 x 1440 virtual monitor.
echo F7 stops input. Do not use the mouse or keyboard until the game closes.
echo Original save held in memory until game exit. Forced termination can lose it.
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 tas_standalone.py demo --virtual
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
 echo Trial stopped. Check work\recorder\runs for details.
 pause
)
popd
exit /b %RESULT%
