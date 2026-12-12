@echo off
cd /d "%~dp0"
python src\check.py --open
if errorlevel 1 pause
