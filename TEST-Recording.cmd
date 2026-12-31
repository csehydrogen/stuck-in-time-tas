@echo off
setlocal
title Stuck in Time - TEST-Recording
pushd "%~dp0work"
echo This six-loop test holds your original save in memory only.
echo The TAS restores it after the game closes. A forced exit may lose your save.
echo Keep the 2560 x 1440 display on. F7 stops TAS input.
echo Keep this window open after the game closes while the TAS renders the LiveSplit Core timer.
echo The TAS keeps the raw game video and input logs in work\recorder\runs.
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 tas_standalone.py demo
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
 echo The TAS stopped. See work\recorder\runs for details.
 pause
)
popd
exit /b %RESULT%
