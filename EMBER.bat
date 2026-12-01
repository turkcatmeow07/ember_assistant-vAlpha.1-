@echo off
rem EMBER arayuzunu proje icin kurulan desteklenen Python ortami ile acar.
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo EMBER Python ortami bulunamadi. Once KURULUM.bat dosyasini calistir.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 (
  echo EMBER yanlis Python surumuyle kurulmus. KURULUM.bat dosyasini yeniden calistir.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" app\ember_arayuz.pyw
