@echo off
rem Brings the clips in Ready into the Unreal project. Close that project in Unreal first.
set "PROJECT=D:\JonF_Claude\JonF.uproject"
rem The project's own cache on the fast drive, so it does not fill another one
if exist "D:\JonF_Claude\DDC" set "UE-LocalDataCachePath=D:\JonF_Claude\DDC"
set "JONF_SRC=%~dp0Ready"
set "TOOL=%~dp0Converter\Tools\unreal\import_clips.py"
if not exist "%TOOL%" set "TOOL=%~dp0..\Tools\unreal\import_clips.py"
if not exist "%JONF_SRC%\Ready.json" echo Nothing is ready yet. Run 1_Convert.bat first. & pause & exit /b 1
"D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJECT%" -ExecutePythonScript="%TOOL%" -RenderOffscreen -unattended -nosplash -nosound
if exist "%JONF_SRC%\import_log.txt" if not defined JONF_QUIET start "" "%JONF_SRC%\import_log.txt"
