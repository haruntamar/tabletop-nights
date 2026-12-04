@echo off
rem Runs dev.ps1 (next to this file) without changing the PowerShell execution policy. Usage: scripts\dev help
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0dev.ps1" %*
