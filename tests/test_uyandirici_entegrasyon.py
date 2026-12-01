# -*- coding: utf-8 -*-
"""Uyandırıcı (ember_uyanici.py) ile sunucu arasındaki uçtan uca akış. Ses kütüphanesi ve mikrofon gerekmez:
metin tanıyıcı yerine tanıyıcı çıktısı elle verilir.   python -m pytest test_uyandirici_entegrasyon.py"""
import importlib
import sys
import threading
import time

import pytest

import test_arayuz_api as ta
from test_uyan_sunucu import SahteSes, cagir, sv  # noqa: F401  (sv: sunucu hazırlayan fixture)
from uyan_akis import Eylem


@pytest.fixture
def uy(sv, monkeypatch):  # noqa: F811
    mod, port = sv
    eski = sys.stdout, sys.stderr
    try:
        u = importlib.import_module("ember_uyanici")        # içe aktarırken günlük dosyasına yönlendirir
    finally:
        sys.stdout, sys.stderr = eski
    monkeypatch.setattr(u, "ADRES", f"http://127.0.0.1:{port}")
    baslatmalar = []
    monkeypatch.setattr(u, "baslat", lambda: baslatmalar.append(time.time()))
    monkeypatch.setattr(u, "gunluge", lambda *a: None)
    while not u.KUYRUK.empty():
        u.KUYRUK.get_nowait()
    if not getattr(u, "_test_iscisi", False):               # tek gönderici iş parçacığı; kuyruğu tek tüketici boşaltsın
        u._test_iscisi = True
        threading.Thread(target=u.gonderici, daemon=True).start()
    u.AKIS.komut_bekle = 0.0
    u.AKIS._sozu_sifirla()
    return u, mod, port, baslatmalar


def bekle(kosul, sn=5):
    son = time.time() + sn
    while time.time() < son:
        if kosul():
            return True
        time.sleep(0.05)
    return False


def tani(u, metin_kismi, metin_son):
    for e in u.AKIS.kismi(metin_kismi) + u.AKIS.son(metin_son):
        u.KUYRUK.put((time.time(), e))


def test_first_run_microphone_preference_is_closed_by_default(uy, tmp_path, monkeypatch):
    u = uy[0]
    monkeypatch.setattr(u, "KONTROL_DOSYASI", tmp_path / "mikrofon_kontrol.json")
    monkeypatch.setattr(u.sys, "argv", ["ember_uyanici.py"])

    assert u.baslangic_tercihini_uygula() is False
    import json
    assert json.loads(u.KONTROL_DOSYASI.read_text(encoding="utf-8"))["acik"] is False


def test_explicit_microphone_start_overrides_closed_preference(uy, tmp_path, monkeypatch):
    u = uy[0]
    monkeypatch.setattr(u, "KONTROL_DOSYASI", tmp_path / "mikrofon_kontrol.json")
    monkeypatch.setattr(u.sys, "argv", ["ember_uyanici.py", "--mic-on"])

    assert u.baslangic_tercihini_uygula() is True


def test_startup_installer_flag_only_saves_explicit_opt_in(uy, tmp_path, monkeypatch):
    u = uy[0]
    monkeypatch.setattr(u, "KONTROL_DOSYASI", tmp_path / "mic" / "mikrofon_kontrol.json")
    monkeypatch.setattr(u.sys, "argv", ["ember_uyanici.py", "--enable-wake"])

    assert u.main() == 0
    assert u.kontrol_oku() is True


def test_hey_amber_saat_kac_sayfaya_ulasir(uy):
    u, mod, port, bas = uy
    cagir(port, "/nabiz")
    tani(u, "hey amber", "hey amber saat kaç")
    assert bekle(lambda: mod.D["uyan"]["komut"] == "saat kaç")
    assert bas == []                                        # pencere varken yeni kopya başlatılmaz


def test_yalniz_ember_sonra_komut(uy):
    u, mod, port, bas = uy
    cagir(port, "/nabiz")
    tani(u, "ember", "ember")
    assert bekle(lambda: mod.D["uyan"]["n"] == 1)
    tani(u, "", "yarın hava nasıl")
    assert bekle(lambda: mod.D["uyan"]["komut"] == "yarın hava nasıl")


def test_ember_dur_konusan_embri_keser(uy):
    u, mod, port, bas = uy
    cagir(port, "/nabiz")
    mod.es = SahteSes()
    mod.seviye["t"] = time.time()
    tani(u, "ember dur", "ember dur")
    assert bekle(lambda: mod.dur.is_set())
    assert mod.D["uyan"]["n"] == 0


def test_ember_konusurken_kendi_sesini_duyunca_tetiklenmez(uy):
    u, mod, port, bas = uy
    cagir(port, "/nabiz")
    mod.es = SahteSes()
    mod.seviye["t"] = time.time()
    tani(u, "ember", "ember bugün hava güzel")
    time.sleep(0.5)
    assert mod.D["uyan"]["n"] == 0 and not mod.dur.is_set()


def test_yanlis_pozitifler_sunucuya_gitmez(uy):
    u, mod, port, bas = uy
    for m in ("ambarda ne var", "bugün hava güzel", "dün ember ile konuştum"):
        tani(u, m, m)
    time.sleep(0.5)
    assert mod.D["uyan"]["n"] == 0 and u.KUYRUK.empty()


def test_pencere_yoksa_pencere_acilir(uy):
    u, mod, port, bas = uy                                  # sunucu var, nabız yok = pencere yok
    tani(u, "ember", "ember saat kaç")
    assert bekle(lambda: len(bas) >= 1)
    assert bekle(lambda: mod.D["uyan"]["komut"] == "saat kaç")


def test_sunucu_yokken_ses_dongusu_bloklanmaz_ve_komut_korunur(uy, monkeypatch):
    u, mod, port, bas = uy
    gercek = u.ADRES
    monkeypatch.setattr(u, "ADRES", "http://127.0.0.1:9")   # kapalı port
    t0 = time.time()
    tani(u, "ember", "ember saat kaç")
    assert time.time() - t0 < 0.2                           # kuyruğa atmak bloklamaz
    assert bekle(lambda: len(bas) >= 1)                     # EMBER başlatılmak istendi
    monkeypatch.setattr(u, "ADRES", gercek)                 # sunucu "ayağa kalktı"
    assert bekle(lambda: mod.D["uyan"]["komut"] == "saat kaç", 8)


def test_kisayol_konusmuyorsa_uyandirir(uy):
    u, mod, port, bas = uy
    cagir(port, "/nabiz")
    u.AKIS.komut_bekle_ac()
    u.KUYRUK.put((time.time(), Eylem("", "kisayol")))
    assert bekle(lambda: mod.D["uyan"]["n"] == 1)


def test_anlasilir_hata_mesajlari(uy):
    u = uy[0]
    assert "model" in u.anlasilir_hata(FileNotFoundError("vosk_model"))
    assert "paket" in u.anlasilir_hata(ImportError("vosk"))
    assert "Mikrofon" in u.anlasilir_hata(RuntimeError("PortAudio error"))


def test_sesli_mikrofon_kapat_eylemi_akisi_kapatir(uy, tmp_path, monkeypatch):
    u = uy[0]
    monkeypatch.setattr(u, "KONTROL_DOSYASI", tmp_path / "mikrofon_kontrol.json")
    u.MIKROFON_ETKIN.set()
    u._eylem_uygula(Eylem("", "mikrofon_kapat"))
    assert not u.MIKROFON_ETKIN.is_set()
    assert u.DURUM["mod"] == "kapali"
    import json
    assert json.loads(u.KONTROL_DOSYASI.read_text(encoding="utf-8"))["acik"] is False


def test_mikrofon_aygiti_tercihi_varsayilanin_onune_gecer(uy, tmp_path, monkeypatch):
    u = uy[0]
    import json
    monkeypatch.setattr(u, "MIKROFON_AYARLARI", tmp_path / "mikrofon_ayarlari.json")
    u.MIKROFON_AYARLARI.write_text(json.dumps({"cihaz_adi": "USB Mikrofon"}), encoding="utf-8")

    class SahteSD:
        default = type("Default", (), {"device": (1, 2)})()
        def query_devices(self):
            return [
                {"name": "Dahili Mikrofon", "max_input_channels": 1, "default_samplerate": 44100, "hostapi": 0},
                {"name": "USB Mikrofon", "max_input_channels": 2, "default_samplerate": 48000, "hostapi": 1},
                {"name": "Hoparlör", "max_input_channels": 0, "default_samplerate": 48000, "hostapi": 1},
            ]
        def query_hostapis(self):
            return [{"name": "MME"}, {"name": "Windows WASAPI"}]

    no, bilgi = u.mikrofon_aygiti_bul(SahteSD())
    assert no == 1 and bilgi["name"] == "USB Mikrofon"


def test_mikrofon_aygiti_yoksa_varsayilan_disinda_ilk_giris_kullanilir(uy):
    u = uy[0]
    class SahteSD:
        default = type("Default", (), {"device": (-1, 2)})()
        def query_devices(self):
            return [
                {"name": "Sanal Çıkış", "max_input_channels": 0, "default_samplerate": 48000},
                {"name": "USB Mikrofon", "max_input_channels": 1, "default_samplerate": 48000},
            ]
    no, bilgi = u.mikrofon_aygiti_bul(SahteSD())
    assert no == 1 and bilgi["name"] == "USB Mikrofon"


def test_16000_desteklenmiyorsa_yerel_ornekleme_hizi_kullanilir(uy):
    u = uy[0]
    class SahteSD:
        def check_input_settings(self, device, channels, dtype, samplerate):
            if samplerate != 48000:
                raise ValueError("unsupported rate")
    assert u.mikrofon_hiz_adaylari(SahteSD(), 0, {"default_samplerate": 48000}) == [48000]


def test_48khz_pcm_vosk_icin_16khzye_donusturulur(uy):
    np = pytest.importorskip("numpy", reason="Mikrofon ses dönüştürme testleri requirements-mic.txt ister")
    u = uy[0]
    kaynak = np.tile(np.arange(3, dtype=np.int16), 16000).tobytes()
    sonuc = u.pcm_16k(kaynak, 48000, np)
    assert len(sonuc) == 16000 * 2
    assert len(np.frombuffer(sonuc, dtype=np.int16)) == 16000


def test_441khz_pcm_vosk_icin_16khzye_donusturulur(uy):
    np = pytest.importorskip("numpy", reason="Mikrofon ses dönüştürme testleri requirements-mic.txt ister")
    u = uy[0]
    kaynak = np.arange(44100, dtype=np.int16).tobytes()
    sonuc = u.pcm_16k(kaynak, 44100, np)
    assert len(np.frombuffer(sonuc, dtype=np.int16)) == 16000


def test_mikrofon_istegi_gercek_akim_acilmadan_aktif_gosterilmez(uy, tmp_path, monkeypatch):
    u = uy[0]
    import json
    monkeypatch.setattr(u, "DURUM_DOSYASI", tmp_path / "durum.json")
    u.CIKIS.clear()
    u.MIKROFON_ETKIN.set()
    u.AKIM_AKTIF.clear()
    u.DURUM.update(mod="basliyor", ayrinti="mikrofon akışı başlatılıyor")
    t = threading.Thread(target=u.durum_yaz, daemon=True)
    t.start()
    try:
        assert bekle(lambda: u.DURUM_DOSYASI.exists())
        d = json.loads(u.DURUM_DOSYASI.read_text(encoding="utf-8"))
        assert d["mikrofon_isteniyor"] is True
        assert d["mikrofon_acik"] is False
        assert d["mod"] == "basliyor"
    finally:
        u.CIKIS.set()
        t.join(timeout=2)
        u.MIKROFON_ETKIN.clear()
        u.AKIM_AKTIF.clear()
        u.CIKIS.clear()


def test_durum_dosyasi_akim_surumu_ve_gercek_akim_durumunu_yazar(uy, tmp_path, monkeypatch):
    u = uy[0]
    import json
    monkeypatch.setattr(u, "DURUM_DOSYASI", tmp_path / "durum.json")
    u.CIKIS.clear()
    u.MIKROFON_ETKIN.set()
    u.AKIM_AKTIF.set()
    u.DURUM.update(mod="dinliyor", cihaz="USB Mikrofon", ornekleme_hizi=48000)
    t = threading.Thread(target=u.durum_yaz, daemon=True)
    t.start()
    try:
        assert bekle(lambda: u.DURUM_DOSYASI.exists())
        d = json.loads(u.DURUM_DOSYASI.read_text(encoding="utf-8"))
        assert d["surum"] == u.MIKROFON_SURUMU
        assert d["mikrofon_acik"] is True
        assert d["mikrofon_isteniyor"] is True
        assert d["cihaz"] == "USB Mikrofon" and d["ornekleme_hizi"] == 48000
    finally:
        u.CIKIS.set()
        t.join(timeout=2)
        u.MIKROFON_ETKIN.clear()
        u.AKIM_AKTIF.clear()
        u.CIKIS.clear()


def test_mikrofon_bicim_adaylari_stereo_float32_yedegi(uy):
    u = uy[0]
    class SahteSD:
        def check_input_settings(self, device, channels, dtype, samplerate):
            if channels != 2 or dtype != "float32" or samplerate != 48000:
                raise ValueError("unsupported input format")
    bicimler = u.mikrofon_bicim_adaylari(
        SahteSD(), 0, {"default_samplerate": 48000, "max_input_channels": 2}
    )
    assert (48000, 2, "float32") in bicimler
    assert bicimler[0] == (48000, 2, "float32")


def test_stereo_float32_mikrofon_verisi_mono_int16ye_cevrilir(uy):
    np = pytest.importorskip("numpy", reason="Mikrofon ses dönüştürme testleri requirements-mic.txt ister")
    u = uy[0]
    # İki örnek kare: L/R = (0.5, -0.5), (1.0, 0.0); ortalama mono beklenir.
    veri = np.array([0.5, -0.5, 1.0, 0.0], dtype=np.float32).tobytes()
    sonuc = u.pcm_mono_int16(veri, "float32", 2, np)
    assert sonuc.dtype == np.int16
    assert len(sonuc) == 2
    assert abs(int(sonuc[0])) <= 1
    assert 16000 <= int(sonuc[1]) <= 16400


def test_float32_mikrofon_verisi_int16ye_cevrilir(uy):
    np = pytest.importorskip("numpy", reason="Mikrofon ses dönüştürme testleri requirements-mic.txt ister")
    u = uy[0]
    veri = np.array([-1.0, 0.0, 1.0], dtype=np.float32).tobytes()
    sonuc = u.pcm_mono_int16(veri, "float32", 1, np)
    assert sonuc.tolist() == [-32767, 0, 32767]


def test_mikrofon_aygiti_ayni_adli_girislerde_secili_host_apiyi_kullanir(uy, tmp_path, monkeypatch):
    u = uy[0]
    import json
    monkeypatch.setattr(u, "MIKROFON_AYARLARI", tmp_path / "mikrofon_ayarlari.json")
    u.MIKROFON_AYARLARI.write_text(json.dumps({
        "cihaz_adi": "Mikrofon", "host_api": "windows wasapi"
    }), encoding="utf-8")

    class SahteSD:
        default = type("Default", (), {"device": (0, 0)})()
        def query_devices(self):
            return [
                {"name": "Mikrofon", "max_input_channels": 1, "default_samplerate": 48000, "hostapi": 0},
                {"name": "Mikrofon", "max_input_channels": 1, "default_samplerate": 48000, "hostapi": 1},
            ]
        def query_hostapis(self):
            return [{"name": "MME"}, {"name": "Windows WASAPI"}]

    no, bilgi = u.mikrofon_aygiti_bul(SahteSD())
    assert no == 1 and bilgi["hostapi"] == 1


def test_mikrofon_tani_cift_cikti_ekran_ve_dosyaya_yazar():
    import io
    from mikrofon_testi import CiftCikti
    ekran = io.StringIO()
    dosya = io.StringIO()
    cikti = CiftCikti(ekran, dosya)
    assert cikti.write("mikrofon tanısı\n") == len("mikrofon tanısı\n")
    cikti.flush()
    assert ekran.getvalue() == "mikrofon tanısı\n"
    assert dosya.getvalue() == "mikrofon tanısı\n"


def test_mikrofon_bicim_adaylarinda_aygitin_yerel_hizi_once_denenir(uy):
    u = uy[0]
    class SahteSD:
        def check_input_settings(self, device, channels, dtype, samplerate):
            if samplerate not in (48000, 16000):
                raise ValueError("unsupported")
    bicimler = u.mikrofon_bicim_adaylari(
        SahteSD(), 0, {"default_samplerate": 48000, "max_input_channels": 1}
    )
    assert bicimler[0] == (48000, 1, "int16")
