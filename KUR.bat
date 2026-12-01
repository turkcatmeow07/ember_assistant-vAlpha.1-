@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo HATA: EMBER'in Python ortami bulunamadi.
  echo Once KURULUM.bat dosyasini calistir.
  if /i not "%~1"=="--from-setup" pause
  exit /b 1
)

.venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 (
  echo HATA: EMBER ortami Python 3.11-3.13 degil.
  echo EMA Lightning icin desteklenen bir Python ortami gerekiyor.
  if /i not "%~1"=="--from-setup" pause
  exit /b 1
)

set "PY=.venv\Scripts\python.exe"
echo ============================================================
echo EMBER SES CIKISI - EMA LIGHTNING
echo ============================================================
echo Kullanilan Python:
%PY% --version
echo.
echo Bu kurulum EMA Lightning hoparlor cikisini ve 'Ember' uyandirma icin
echo mikrofon paketlerini (Vosk, cevrimdisi) kurar.
echo.
%PY% -m pip install --upgrade pip
if errorlevel 1 goto hata
%PY% -m pip install -r requirements-voice.txt
if errorlevel 1 goto hata

%PY% -c "import numpy, sounddevice, ema_lightning; print('EMA Lightning ses cikisi paketleri dogrulandi.')"
if errorlevel 1 goto hata

echo.
echo ============================================================
echo EMBER UYANDIRMA - MIKROFON (VOSK, CEVRIMDISI)
echo ============================================================
%PY% -m pip install -r requirements-mic.txt
if errorlevel 1 goto mik_hata
%PY% -c "import numpy, sounddevice, vosk; print('Mikrofon paketleri dogrulandi.')"
if errorlevel 1 goto mik_hata
if exist "app\vosk_model\" goto model_var
echo Turkce ses modeli indiriliyor (yaklasik 35 MB, Apache 2.0)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $z=Join-Path $env:TEMP 'vosk-tr.zip'; Invoke-WebRequest -UseBasicParsing 'https://alphacephei.com/vosk/models/vosk-model-small-tr-0.3.zip' -OutFile $z; Expand-Archive -Force $z 'app'; Rename-Item 'app\vosk-model-small-tr-0.3' 'vosk_model'; Remove-Item $z"
if errorlevel 1 goto mik_hata
:model_var
echo Mikrofon paketleri ve Turkce model hazir.
goto mik_bitti

:mik_hata
echo.
echo UYARI: Mikrofon/uyandirma kurulumu tamamlanamadi. Hoparlor cikisi etkilenmez;
echo EMBER yazili olarak calisir. Hata ayrintisi yukaridadir. Interneti kontrol edip KUR.bat'i yeniden calistir.

:mik_bitti
echo.
echo Ses cikisi paketleri kuruldu.
echo Simdi scripts\windows\SES_TEST.bat dosyasini calistirarak hoparloru dene.
if /i not "%~1"=="--from-setup" pause
exit /b 0

:hata
echo.
echo EMA Lightning kurulumu tamamlanamadi.
echo Hata ayrintisi yukaridadir. Python 3.13 ve internet baglantisini kontrol et.
if /i not "%~1"=="--from-setup" pause
exit /b 1
