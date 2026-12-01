@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" "app\uzak_erisim_yonet.py" durdur
pause
