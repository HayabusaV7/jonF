@echo off
rem Brings the clips in Ready into the Unreal project. Close that project in Unreal first.
set "PROJECT=D:\JonF_Claude\JonF.uproject"
set "JONF_SRC=%~dp0Ready"
if not exist "%JONF_SRC%\Ready.json" echo Nothing is ready yet. Run 1_Convert.bat first. & pause & exit /b 1
"D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJECT%" -ExecutePythonScript="%~dp0..\Tools\unreal\import_clips.py" -unattended -nosplash
if exist "%JONF_SRC%\import_log.txt" start "" "%JONF_SRC%\import_log.txt"
