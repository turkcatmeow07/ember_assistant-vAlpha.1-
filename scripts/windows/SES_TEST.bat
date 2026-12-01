@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo EMBER Python ortami bulunamadi. Once KURULUM.bat dosyasini calistir.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 (
  echo EMBER ortaminda desteklenmeyen Python var. KURULUM.bat dosyasini yeniden calistir.
  pause
  exit /b 1
)
.venv\Scripts\python.exe app\ses_test.py "Merhaba, ben EMBER. Ses sistemim calisiyor."
if errorlevel 1 (
  echo.
  echo Ses testi basarisiz. EMA Lightning, ses aygiti veya model indirme hatasi olabilir.
  echo Ayrintilar yukarida yaziyor.
)
pause
