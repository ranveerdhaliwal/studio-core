@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0engine\scripts\open_sample_desk.ps1"
if errorlevel 1 pause
