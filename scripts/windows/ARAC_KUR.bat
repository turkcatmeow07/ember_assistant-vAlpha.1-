@echo off
setlocal EnableExtensions
cd /d "%~dp0..\.."
title EMBER - Arac katmani kurulumu
if not exist ".venv\Scripts\python.exe" (
  echo HATA: Once KURULUM.bat calistir.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements-araclar.txt
if errorlevel 1 (
  echo HATA: Paketler kurulamadi. Yukaridaki mesaji kontrol et.
  pause
  exit /b 1
)
if not exist "app\data\araclar.json" copy "app\data\araclar.ornek.json" "app\data\araclar.json" >nul
echo.
echo Tamam. Internet araci hazir. MCP icin app\data\mcp.ornek.json dosyasini app\data\mcp.json olarak kopyalayip duzenle.
pause
