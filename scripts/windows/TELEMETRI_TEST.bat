@echo off
setlocal EnableExtensions
cd /d "%~dp0\..\.."

if not exist ".venv\Scripts\python.exe" (
  echo EMBER sanal ortami bulunamadi. Once KURULUM.bat dosyasini calistir.
  pause
  exit /b 1
)

.venv\Scripts\python.exe app\diagnostics\telemetri_test.py
set "SONUC=%ERRORLEVEL%"
echo.
if "%SONUC%"=="0" (
  echo Telemetri tanisi basarili.
) else (
  echo Telemetri tanisi tamamlanamadi. Yukaridaki hata/uyariyi incele.
)
pause
exit /b %SONUC%
