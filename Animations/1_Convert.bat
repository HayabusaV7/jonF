@echo off
rem Turns everything in Drop into clips for our characters. Add a word to do only files with that word in their name, and "again" to redo them.
set "BLENDER=E:\Game Dev\blender.exe"
set "JONF_ANIM=%~dp0."
set "TOOL=%~dp0Converter\Tools\anim\drop.py"
if not exist "%TOOL%" set "TOOL=%~dp0..\Tools\anim\drop.py"
if not exist "%BLENDER%" echo Blender was not found at "%BLENDER%". Change that line in this file. & pause & exit /b 1
"%BLENDER%" --background --factory-startup --python "%TOOL%" -- %*
if exist "%~dp0Ready\Report.txt" if not defined JONF_QUIET start "" "%~dp0Ready\Report.txt"
if not defined JONF_QUIET pause
