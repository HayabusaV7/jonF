@echo off
rem Turns everything in Drop into clips for our characters. Add a word to do only files with that word in their name, and "again" to redo them.
set "BLENDER=E:\Game Dev\blender.exe"
if not exist "%BLENDER%" echo Blender was not found at "%BLENDER%". Change that line in this file. & pause & exit /b 1
"%BLENDER%" --background --factory-startup --python "%~dp0..\Tools\anim\drop.py" -- %*
if exist "%~dp0Ready\Report.txt" start "" "%~dp0Ready\Report.txt"
pause
