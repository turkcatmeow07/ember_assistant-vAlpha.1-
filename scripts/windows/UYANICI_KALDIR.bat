@echo off
set "K=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\EMBER Uyandirici.lnk"
if exist "%K%" (
  del /q "%K%"
  echo Otomatik baslangic kisayolu kaldirildi.
) else (
  echo Otomatik baslangic kisayolu zaten yok.
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine -match 'ember_uyanici\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo Calisan uyandirici kapatildi.
pause
