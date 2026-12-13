@echo off
rem Double-click to set up Campus OS (installs what is missing, after asking).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
pause
