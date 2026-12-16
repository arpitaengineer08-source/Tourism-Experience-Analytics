@echo off
REM One-click setup + launch for Windows (cmd or double-click). Requires Python 3.9+ on PATH.
cd /d "%~dp0"
where python >nul 2>nul || (echo Python was not found. Install Python 3.9+ from python.org and tick "Add to PATH". & pause & exit /b 1)
python scripts\setup_and_run.py %*
pause
