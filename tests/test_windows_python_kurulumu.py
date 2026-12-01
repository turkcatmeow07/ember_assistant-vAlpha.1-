from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "scripts" / "windows"


def read_bat(name: str) -> str:
    candidates = (ROOT / name, WINDOWS / name, ROOT / "app" / name)
    path = next((candidate for candidate in candidates if candidate.exists()), None)
    if path is None:
        raise FileNotFoundError(name)
    return path.read_text(encoding="utf-8", errors="replace").lower()


def test_installer_prefers_supported_python_versions():
    script = read_bat("KURULUM.bat")
    assert "py -%%v" in script
    assert "(3.13 3.12 3.11)" in script
    assert "python 3.15" in script
    assert "python-31317" in script


def test_installer_recreates_only_incompatible_virtual_environment():
    script = read_bat("KURULUM.bat")
    assert 'if exist ".venv\\scripts\\python.exe"' in script
    assert 'rmdir /s /q ".venv"' in script
    assert "data" not in script.split('rmdir /s /q ".venv"')[0][-100:]
    assert '.venv\\scripts\\python.exe -c "import sys;' in script


def test_voice_installer_never_falls_back_to_system_python():
    script = read_bat("KUR.bat")
    assert 'if not exist ".venv\\scripts\\python.exe"' in script
    assert 'set "py=.venv\\scripts\\python.exe"' in script
    assert 'set "py=python"' not in script


def test_voice_installer_installs_microphone_packages_and_turkish_model_non_fatally():
    script = read_bat("KUR.bat")
    assert "requirements-mic.txt" in script
    assert "vosk-model-small-tr-0.3.zip" in script
    assert "app\\vosk_model" in script
    assert "mik_hata" in script           # mikrofon kurulumu başarısız olsa da hoparlör kurulumu geçerli kalır


def test_wake_scripts_use_project_venv_and_helper():
    wake = read_bat("UYANICI.bat")
    assert ".venv\\scripts\\pythonw.exe" in wake
    assert "ember_uyanici.py" in wake
    assert "devre disidir" not in wake
    kur = read_bat("UYANICI_KUR.bat")
    assert "ember_uyanici.py" in kur and "startup" in kur
    kaldir = read_bat("UYANICI_KALDIR.bat")
    assert "ember uyandirici.lnk" in kaldir
    test = read_bat("MIKROFON_TEST.bat")
    assert "mikrofon_testi.py" in test and ".venv\\scripts\\python.exe" in test


def test_runtime_launchers_require_the_project_virtual_environment():
    for name in ("EMBER.bat", "SES_TEST.bat", "GUVENLI_GUNCELLE.bat", "UZAK_ERISIM_KUR.bat", "UZAK_ERISIM_DURUM.bat", "UZAK_ERISIM_DURDUR.bat"):
        script = read_bat(name)
        assert '.venv\\scripts\\python.exe' in script
        assert "pythonw ember" not in script


def test_obsolete_ngrok_launchers_are_removed_from_current_release():
    for path in (
        ROOT / "app" / "ngrok_hazirla.py",
        ROOT / "app" / "ngrok_tunel_baslat.py",
        ROOT / "app" / "ngrok_dogrula.py",
        WINDOWS / "NGROK_BASLAT.bat",
        WINDOWS / "NGROK_DURDUR.bat",
        WINDOWS / "NGROK_TEST.bat",
        WINDOWS / "NGROK_YENILE.bat",
    ):
        assert not path.exists(), f"Eski ngrok aracı hâlâ pakette: {path}"


def test_graphify_and_cognee_are_separated_from_personal_data():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").lower()
    graphignore = (ROOT / ".graphifyignore").read_text(encoding="utf-8").lower()
    for name in ("app/data/ngrok_ember.yml", "app/data/ngrok_erisim.txt", "app/data/ember_asistan.db"):
        assert name in gitignore
        assert name in graphignore


def test_memory_pilot_does_not_fall_back_to_python_315():
    script = read_bat("HAFIZA_PILOT_KUR.bat")
    assert "(3.13 3.12 3.11)" in script
    assert "if not defined py goto python_yok" in script
    assert ":python_yok" in script
    assert "3,13" in script
