@echo off
cd /d "%~dp0"
python cooked.py %*
if errorlevel 1 pause
