@echo off
rem Starts the Certificate Generator. All the setup logic lives in run.ps1;
rem this file only launches it, so double-clicking run.bat works the same.
rem If double-clicking this file does nothing (some antivirus software blocks
rem .bat files), right-click "run.ps1" and choose "Run with PowerShell".
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1"
if errorlevel 1 pause
