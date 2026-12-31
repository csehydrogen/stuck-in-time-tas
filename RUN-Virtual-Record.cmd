@echo off
setlocal
title Stuck in Time - RUN-Virtual-Record
pushd "%~dp0work"
echo WARNING - This run clears your current save and slots WITHOUT A BACKUP.
echo The TAS starts a new game, plays to Ending 3 and keeps the new progress.
echo Virtual display required at 2560 x 1440 with Windows scale set to 100%%.
echo Keep this session unlocked. Leave keyboard and mouse free. F7 stops TAS input.
echo Keep this window open after the game closes while the TAS renders the LiveSplit Core timer.
echo The TAS keeps the raw game video and input logs in work\recorder\runs.
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 tas_standalone.py run --virtual
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
 echo The TAS stopped. See work\recorder\runs for details.
 pause
)
popd
exit /b %RESULT%
