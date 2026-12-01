@echo off
setlocal
cd /d "%~dp0..\.."
echo ============================================================
echo PYTHON SURUM KONTROLU - EMBER
echo ============================================================
echo Kurulu Python surumleri:
py -0p
if errorlevel 1 (
  echo Python Launcher bulunamadi. PATH uzerindeki Python:
  python --version
)
echo.
echo EMBER ses motoru icin Python 3.11, 3.12 veya 3.13 kullan.
echo Python 3.15 bu surumde EMA normalizer-tr bagimliligi tarafindan desteklenmiyor.
echo Python 3.15'i kaldirmana gerek yok; 3.13 yanina kurulabilir.
pause
