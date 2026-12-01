@echo off
setlocal EnableExtensions
cd /d "%~dp0"

rem EMBER yalnizca Python 3.11-3.13 ile kurulur. 3.15 sistem Python'una dokunulmaz.
set "BASE_PY="
set "VENV_OK="

rem Var olan ortam uygunsa yeniden kullan.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
  if not errorlevel 1 set "VENV_OK=1"
)

if defined VENV_OK goto ortam_hazir

rem Python Launcher'da uygun surumu en yenisinden eskiye dogru ara.
for %%V in (3.13 3.12 3.11) do (
  py -%%V -c "import sys" >nul 2>&1
  if not errorlevel 1 (
    set "BASE_PY=py -%%V"
    goto python_bulundu
  )
)

rem Launcher yoksa PATH uzerindeki python'u yalnizca uygun surumse kabul et.
python -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if not errorlevel 1 set "BASE_PY=python"

if not defined BASE_PY goto python_yok

:python_bulundu
echo Uygun Python bulundu: %BASE_PY%
if exist ".venv" (
  echo Eski veya uyumsuz EMBER sanal ortami yenileniyor...
  rmdir /s /q ".venv"
  if exist ".venv" goto hata
)
%BASE_PY% -m venv .venv
if errorlevel 1 goto hata

:ortam_hazir
echo.
echo Kullanilan EMBER Python surumu:
.venv\Scripts\python.exe --version
.venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" >nul 2>&1
if errorlevel 1 (
  echo HATA: .venv Python 3.11-3.13 araliginda degil.
  goto python_yok
)

echo.
echo Gerekli temel paketler yukleniyor...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto hata
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto hata

echo.
echo Simdi EMA Lightning hoparlor cikisi ve mikrofon uyandirma paketleri kuruluyor...
call "%~dp0KUR.bat" --from-setup
if errorlevel 1 goto hata

echo.
echo Ilk kurulum tamamlandi.
echo API anahtari guvenligini scripts\windows\GUVENLI_GUNCELLE.bat ile tamamla.
echo scripts\windows\SES_TEST.bat ile hoparloru dene; ardindan EMBER.bat dosyasini ac. Acilista 'Ember' / 'Hey Ember' uyandirmasi dinlemeye baslar.
pause
exit /b 0

:python_yok
echo.
echo ============================================================
echo UYUMLU PYTHON BULUNAMADI
echo ============================================================
echo Bilgisayarinda Python 3.15 bulunuyor, ancak EMA Lightning'in
echo normalizer-tr bagimliligi Python 3.15'i henuz desteklemiyor.
echo Python 3.13 kur; Python 3.15'i kaldirman gerekmiyor.
echo.
echo Resmi indirme sayfasi:
echo https://www.python.org/downloads/release/python-31317/
echo.
echo Windows installer (64-bit) secenegini indirip kur.
echo Kurulumdan sonra bu dosyayi yeniden calistir.
echo.
echo Yuklu Python surumlerini gormek icin Komut Istemi'nde:
echo py -0p
pause
exit /b 1

:hata
echo.
echo Kurulum tamamlanamadi. Hata ayrintilari yukaridadir.
echo Python 3.13 kurulu oldugunu ve internet baglantisini kontrol et.
pause
exit /b 1
