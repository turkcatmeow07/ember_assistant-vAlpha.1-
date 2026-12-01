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
echo EMBER uyandirici arka planda baslatiliyor...
start "" ".venv\Scripts\pythonw.exe" "app\ember_uyanici.py" --mic-on
echo.
echo "Ember" ya da "Hey Ember" dediginde dinler. EMBER kapaliysa acar.
echo Ctrl+Alt+M mikrofonu acip kapatir, Ctrl+Alt+E EMBER'i uyandirir.
echo Gunluk: app\data\uyanici.log
pause
