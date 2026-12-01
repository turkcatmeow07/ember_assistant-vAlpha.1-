@echo off
setlocal
cd /d "%~dp0..\.."

rem Graphify yalnizca gelistirme araci olarak ayri uv ortaminda kurulur.
where uv >nul 2>&1
if errorlevel 1 goto uv_yok

echo Graphify CLI kuruluyor...
uv tool install --upgrade graphifyy
if errorlevel 1 goto hata

rem uv aracinin bin klasorunu yalnizca bu betik surecinin PATH'ine ekle.
for /f "delims=" %%I in ('uv tool dir --bin 2^>nul') do set "UV_BIN=%%I"
if defined UV_BIN if exist "%UV_BIN%\graphify.exe" set "PATH=%UV_BIN%;%PATH%"

where graphify >nul 2>&1
if errorlevel 1 goto cli_yok

echo.
echo EMBER projesine Graphify becerisi ekleniyor...
call graphify install --project --platform codex
if errorlevel 1 goto hata

echo.
echo Kurulum tamamlandi.
echo Codex'i EMBER_Gelistirme klasorunde acip su beceri komutunu ver:
echo    $graphify .
echo.
echo Not: Bu komut PowerShell'e degil, Codex'e yazilir.
pause
exit /b 0

:uv_yok
echo uv bulunamadi.
echo Once Windows Terminal veya PowerShell acip su komutu calistir:
echo    winget install astral-sh.uv
echo Kurulum bitince terminali kapatip yeniden ac, sonra bu dosyayi calistir.
pause
exit /b 1

:cli_yok
echo Graphify paketi kuruldu ancak CLI bu terminal oturumunda bulunamadi.
echo uv tool bin klasorunu PATH'e eklemek icin PowerShell'de su komutu calistir:
echo    uv tool update-shell
echo Sonra terminali kapatip ac ve GRAPHIFY_KUR.bat dosyasini yeniden calistir.
pause
exit /b 1

:hata
echo Graphify kurulumu tamamlanamadi. Internet baglantisini ve uv kurulumunu kontrol et.
pause
exit /b 1
