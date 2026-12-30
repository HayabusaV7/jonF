@echo off
rem Double-click to play the sword test without opening the Unreal editor. Alt+F4 closes it.
start "" "D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0JonF.uproject" /Game/JonF/Maps/Slash_Test -game -windowed -ResX=1600 -ResY=900
