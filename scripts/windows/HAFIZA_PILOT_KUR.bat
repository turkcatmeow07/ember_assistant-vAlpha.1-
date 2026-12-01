@echo off
setlocal
cd /d "%~dp0..\.."

echo ============================================================
echo EMBER - KISISEL HAFIZA DENEMESI
echo ============================================================
echo.
echo Bu kurulum Cognee'yi EMBER'in ana Python ortamindan AYRI kurar.
echo Sadece ornek proje notlarini kullanir; profil veya sohbet dosyalarini okumaz.
echo Ilk kurulumda yaklasik 800 MB calisma paketi ve 750 MB civari model gerekebilir.
echo Bu deneme LLM API anahtari kullanmaz; yerel modelleri kullanir.
echo Ilk kurulumda anonim teknik kurulum telemetrisi gonderilebilir; icerik metinleri gonderilmez.
echo.
choice /C EH /M "Hafiza deneme ortamini kurup testi baslatmak istiyor musun? (E/H)"
if errorlevel 2 exit /b 0

set "PY="
for %%V in (3.13 3.12 3.11) do (
  py -%%V -c "import sys" >nul 2>&1
  if not errorlevel 1 (
    set "PY=py -%%V"
    goto python_bulundu
  )
)
python -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=python"
if not defined PY goto python_yok

:python_bulundu
if exist ".venv-hafiza\Scripts\python.exe" (
  .venv-hafiza\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
  if errorlevel 1 (
    echo Eski hafiza ortami uyumsuz Python kullaniyor; yenileniyor...
    rmdir /s /q ".venv-hafiza"
  )
)
if not exist ".venv-hafiza\Scripts\python.exe" (
  echo Ayri hafiza Python ortami olusturuluyor...
  %PY% -m venv .venv-hafiza
  if errorlevel 1 goto hata
)

.venv-hafiza\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 goto python_yok

echo Cognee ve yerel GLiNER bileseni yukleniyor...
.venv-hafiza\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto hata
.venv-hafiza\Scripts\python.exe -m pip install "cognee[gliner]"
if errorlevel 1 goto hata

echo.
echo Yerel Turkce hafiza testi baslatiliyor...
.venv-hafiza\Scripts\python.exe app\hafiza_pilot\cognee_turkce_pilot.py
set "SONUC=%ERRORLEVEL%"
echo.
if not "%SONUC%"=="0" echo Test tamamlanamadi. Hata metnini destek icin saklayabilirsin.
pause
exit /b %SONUC%

:hata
echo.
echo Kurulum basarisiz. EMBER'in ana Python ortamina dokunulmadi.
pause
exit /b 1

:python_yok
echo.
echo Cognee pilotu icin Python 3.11, 3.12 veya 3.13 gerekli.
echo Python 3.15'i kaldirman gerekmiyor; Python 3.13 yanina kurulabilir.
echo https://www.python.org/downloads/release/python-31317/
pause
exit /b 1
