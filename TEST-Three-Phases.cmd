@echo off
setlocal
title Stuck in Time - Three LiveSplit segments
pushd "%~dp0work"
echo Test through Tutorial, Rat Hunt and Scarecrow. Allow about two hours.
echo F7 stops TAS input. Keep the game focused and the 2560 x 1440 display on.
echo Your original save stays in memory during this test. Do not kill the process.
echo When the game closes you can use this PC while the TAS renders the video.
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 tas_standalone.py three
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
 echo Trial stopped. Check work\recorder\runs for details.
 pause
)
popd
exit /b %RESULT%
