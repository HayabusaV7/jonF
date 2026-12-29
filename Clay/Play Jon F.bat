@echo off
title Jon F
cd /d "%~dp0"
call "%USERPROFILE%\.clay\bin\clay.cmd" run
if errorlevel 1 pause
