@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\python.exe" (
  echo EMBER ortami bulunamadi. Once KURULUM.bat dosyasini calistir.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 (
  echo Desteklenmeyen Python surumu. Once KURULUM.bat dosyasini duzelt.
  pause
  exit /b 1
)
echo EMBER guvenli anahtar saklama destegi yukleniyor...
.venv\Scripts\python.exe -m pip install --upgrade "keyring>=25.6,<27"
if errorlevel 1 (
  echo Kurulum basarisiz oldu. Internet baglantisini kontrol et.
  pause
  exit /b 1
)
echo.
echo Tamamlandi. API anahtarlari Windows Kimlik Bilgisi Kasasi'nda saklanir.
pause
