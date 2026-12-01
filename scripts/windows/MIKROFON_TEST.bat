@echo off
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo HATA: EMBER'in Python ortami bulunamadi. Once KURULUM.bat dosyasini calistir.
  pause
  exit /b 1
)
echo EMBER mikrofon testi: 5 saniye sadece ses seviyesi olculur, ses kaydedilmez.
".venv\Scripts\python.exe" "app\diagnostics\mikrofon_testi.py"
pause
