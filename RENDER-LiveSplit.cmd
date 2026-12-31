@echo off
setlocal
title Stuck in Time - LiveSplit post-production
if "%~1"=="" (
 echo Drag the original game MKV onto this file to render a new version.
 echo Keep the matching JSONL, JSON and optional splits CSV beside the MKV.
 pause
 exit /b 1
)
set "TASPY=%~dp0work\recordlab_deps\venv\Scripts\python.exe"
if not exist "%TASPY%" (
 echo Run setup.ps1 first.
 pause
 exit /b 1
)
"%TASPY%" -B -u -X utf8 "%~dp0work\recorder\recompose.py" "%~f1"
if errorlevel 1 (
 pause
 exit /b 1
)
exit /b 0
