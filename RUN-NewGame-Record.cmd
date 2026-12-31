@echo off
setlocal
title Stuck in Time - RUN-NewGame-Record
pushd "%~dp0work"
echo WARNING - This run clears your current save and slots WITHOUT A BACKUP.
echo The TAS starts a new game, plays to Ending 3 and keeps the new progress.
echo Keep the 2560 x 1440 display on. F7 stops TAS input.
echo Keep this window open after the game closes while the TAS renders the LiveSplit Core timer.
echo The TAS keeps the raw game video and input logs in work\recorder\runs.
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 tas_standalone.py run
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
 echo The TAS stopped. See work\recorder\runs for details.
 pause
)
popd
exit /b %RESULT%
