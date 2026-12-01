@echo off
cd /d "%~dp0..\.."
echo Calisan EMBER uyandiricisi kapatiliyor ve mikrofon durum/aygit dosyalari siliniyor...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine -match 'ember_uyanici\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
if exist "app\data\uyanici_durum.json" del /q "app\data\uyanici_durum.json"
if exist "app\data\mikrofon_ayarlari.json" del /q "app\data\mikrofon_ayarlari.json"
if exist "app\data\mikrofon_kontrol.json" del /q "app\data\mikrofon_kontrol.json"
echo Tamam. EMBER yeniden acilinca uyandirici yeniden baslar ve mikrofon varsayilan olarak acik gelir.
pause
