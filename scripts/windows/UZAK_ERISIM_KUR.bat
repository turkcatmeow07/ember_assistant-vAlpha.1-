@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo Python ortamı bulunamadı. Önce KURULUM.bat çalıştır.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "app\uzak_erisim_yonet.py" kur
if errorlevel 1 pause
