@echo off
rem Runs scripts\dev.ps1 without changing the PowerShell execution policy. Usage: .\dev help
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\dev.ps1" %*
