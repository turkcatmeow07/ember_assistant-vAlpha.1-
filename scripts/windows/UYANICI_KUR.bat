@echo off
cd /d "%~dp0..\.."
if not exist ".venv\Scripts\pythonw.exe" (
  echo HATA: EMBER'in Python ortami bulunamadi. Once KURULUM.bat dosyasini calistir.
  pause
  exit /b 1
)
if not exist "app\vosk_model\" (
  echo HATA: Turkce ses modeli yok. Once KUR.bat dosyasini calistir.
  pause
  exit /b 1
)
echo Bu kurulum, Windows acilisinda uyandirici icin mikrofon iznini acar.
".venv\Scripts\python.exe" "app\ember_uyanici.py" --enable-wake
if errorlevel 1 (
  echo Mikrofon tercihi kaydedilemedi; uyandirici kurulumu durduruldu.
  pause
  exit /b 1
)
echo Windows acilisinda EMBER uyandiricisi baslasin diye kisayol olusturuluyor...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$k=(Get-Location).Path; $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Startup')) 'EMBER Uyandirici.lnk')); $s.TargetPath=Join-Path $k '.venv\Scripts\pythonw.exe'; $s.Arguments='ember_uyanici.py'; $s.WorkingDirectory=Join-Path $k 'app'; $s.Save()"
if errorlevel 1 (
  echo Kisayol olusturulamadi.
  pause
  exit /b 1
)
echo Tamam. Bilgisayar acildiginda "Ember" uyandirma sozu otomatik dinlenir.
echo Kaldirmak icin: scripts\windows\UYANICI_KALDIR.bat
pause
