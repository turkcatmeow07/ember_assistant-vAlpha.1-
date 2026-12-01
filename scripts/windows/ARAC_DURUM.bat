@echo off
setlocal EnableExtensions
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo HATA: Once KURULUM.bat calistir.
  pause
  exit /b 1
)
set "PYTHONPATH=%CD%\app"
.venv\Scripts\python.exe -m araclar
pause
