# -*- coding: utf-8 -*-
"""Router ve kontrol denetimi, sahte sunucuya karşı (ağ gerekmez):  python -m pytest test_router.py"""
import datetime
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combo  # noqa: E402
import kontrol  # noqa: E402
import pytest  # noqa: E402
import router  # noqa: E402

SAYAC = {}
SENT_BODIES = {}


@pytest.fixture(autouse=True)
def yalitim(tmp_path, monkeypatch):
    """Testler birbirine ve gerçek data/ klasörüne bulaşmasın: router.yapilandirma ve combo deposu geri alınır."""
    monkeypatch.setattr(router, "yapilandirma", router.yapilandirma)   # _sunucu üzerine yazar, test bitince geri gelir
    monkeypatch.setattr(combo, "DOSYA", tmp_path / "data" / "combolar.json")
    router.SOGUMA.clear()
    router.SOGUMA_NEDEN.clear()
    router.GUNLUK.clear()
    router.kota_defteri.sifirla_test_icin()
    combo.SAYAC.clear()


def _say(ad):
    SAYAC[ad] = SAYAC.get(ad, 0) + 1
    return SAYAC[ad]


class Sahte(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _sse(self, *parcalar):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for p in parcalar:
            self.wfile.write(("data: " + json.dumps({"choices": [{"delta": {"content": p}}]}) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def _hata(self, kod, bekle=None):
        self.send_response(kod)
        if bekle is not None:
            self.send_header("retry-after", str(bekle))
        self.end_headers()
        self.wfile.write(b'{"error":"x"}')

    def do_POST(self):
        govde = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        SENT_BODIES.setdefault(self.path, []).append(govde)
        sistem = govde["messages"][0]["content"]
        n = _say(self.path)
        if self.path == "/limit":           # uzun beklemeli 429
            return self._hata(429, 30)
        if self.path == "/kisa429":         # bir kez kısa 429, sonra cevap
            return self._hata(429, 0) if n == 1 else self._sse("Tamam", " efendim.")
        if self.path == "/yetkisiz":
            return self._hata(401)
        if self.path == "/denetim":         # ilk taslak sen kipinde, uyarıyı görünce düzeltir
            return self._sse("Kendin kur.") if "KONTROL:" not in sistem else self._sse("Siz kurun.")
        if self.path == "/uzun":
            return self._sse("Bu cümle uzun. " * 40)
        self._sse("Tamam", " efendim.")


def _sunucu(rotalar, **sag):
    s = HTTPServer(("127.0.0.1", 0), Sahte)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    taban = f"http://127.0.0.1:{s.server_address[1]}"
    os.environ["SAHTE_ANAHTAR"] = "x" * 24
    router.SOGUMA.clear()
    SAYAC.clear()
    SENT_BODIES.clear()
    router.yapilandirma = lambda: {
        "saglayicilar": {ad: {"adres": taban + yol, "anahtar_adi": "SAHTE_ANAHTAR", "model": "m-" + ad}
                         for ad, yol in sag.items()},
        "rotalar": rotalar,
    }
    return s


def test_uzun_limitte_yedege_gecer_ve_sogutur():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/limit", b="/ok")
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert router.SON["saglayici"] == "b" and router.SOGUMA["a"] > time.time() + 20
    "".join(router.akis("yine", [], sistem="s"))
    assert SAYAC["/limit"] == 1                     # ikinci istekte soğuyan sağlayıcıya gidilmedi
    s.shutdown()


def test_kisa_limitte_ayni_saglayicida_bekler():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/kisa429", b="/ok")
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert router.SON["saglayici"] == "a" and SAYAC["/kisa429"] == 2 and "/ok" not in SAYAC
    provider_address = router.yapilandirma()["saglayicilar"]["a"]["adres"]
    assert router.kota_defteri.gorunum(provider_address)["istek_dakika"] == 2
    assert router.kota_defteri.gorunum(provider_address)["429_saat"] == 1
    s.shutdown()


def test_yetkisiz_kod_401_tasir_ve_sogutmaz():
    s = _sunucu({"sohbet": ["a"]}, a="/yetkisiz")
    for _ in range(2):
        try:
            "".join(router.akis("merhaba", [], sistem="s"))
            assert False
        except router.RouterHatasi as h:
            assert h.kod == 401                     # arayüz bu kodla anahtarı soruyor
    assert SAYAC["/yetkisiz"] == 2                  # anahtar değişince hemen denensin diye soğutma yok
    s.shutdown()


def test_denetim_sen_kipini_duzeltir():
    s = _sunucu({"sohbet": ["a"]}, a="/denetim")
    cevap = "".join(router.akis_denetimli("merhaba", [], sistem="s"))
    assert cevap == "Siz kurun." and SAYAC["/denetim"] == 2
    assert "yeniden soruldu" in router.SON["denetim"][0]
    s.shutdown()


def test_denetim_kapaliyken_sormaz(monkeypatch):
    monkeypatch.setenv("EMBER_DENETIM", "0")
    s = _sunucu({"sohbet": ["a"]}, a="/denetim")
    assert "".join(router.akis_denetimli("merhaba", [], sistem="s")) == "Kendin kur."
    assert SAYAC["/denetim"] == 1
    s.shutdown()


def test_uzun_cevap_akar_ve_denetlenmez():
    s = _sunucu({"sohbet": ["a"]}, a="/uzun")
    parcalar = list(router.akis_denetimli("anlat", [], sistem="s"))
    assert SAYAC["/uzun"] == 1 and len("".join(parcalar)) > 350
    s.shutdown()


def test_sinif():
    assert router.siniflandir("Python'da hesap makinesi yaz") == "kod"
    assert router.siniflandir("Hiçbir şeyin anlamı yok gibi") == "duygusal"
    assert router.siniflandir("Python yazarken çok yorgunum") == "duygusal"   # ağır konu kodun önünde
    assert router.siniflandir("yarın sekize alarm kur") == "sohbet"


def test_saat_yazisi():
    f = router.saat_yazisi
    assert f(datetime.datetime(2026, 11, 24, 11, 34)) == "on bir otuz dört"
    assert f(datetime.datetime(2026, 11, 24, 9, 5)) == "dokuz sıfır beş"
    assert f(datetime.datetime(2026, 11, 24, 20, 0)) == "yirmi"


def test_kontrol_ornekleri():
    assert kontrol.kontrol("Hazır, ekranda. Notları dosyaya kaydediyor.\n```python\nprint(1)\n```") == []
    assert kontrol.kontrol("Efendim, şarj yüzde dörtte. Telefon bu konuşmanın sonunu görmeyebilir.") == []
    assert kontrol.kontrol("Dinlenin, bir iki saat içinde yatış saatiniz geliyor.") == []
    assert kontrol.kontrol("Seçin, hemen başlayın. Uzman da zaman da yeter.") == []
    assert kontrol.kontrol("Sekize kendin kur.")                       # sen kipi
    assert kontrol.kontrol("```python\nx = eval(s)\n```")             # eval
    assert kontrol.kontrol("Even More Brilliant than Expected, Right?\nBeklenenden bile daha parlak, değil mi?")
    assert kontrol.kontrol("Yaptın.") and kontrol.kontrol("Tamam!") and kontrol.kontrol("Elbette efendim.")


# ---- veri politikası süzgeci (7B.2b)
def _siniflar(**siniflar):
    """_sunucu yapılandırmasına sağlayıcı başına veri alanları ekler."""
    eski = router.yapilandirma

    def yeni():
        cfg = eski()
        for ad, alanlar in siniflar.items():
            cfg["saglayicilar"][ad].update(alanlar)
        return cfg

    router.yapilandirma = yeni


GIZLI = {"veri_sinifi": "dogrulanmis_gizli"}


def test_kisisel_degilse_veri_sinifi_rotayi_degistirmez():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/ok2")
    _siniflar(b=GIZLI)
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert router.SON["saglayici"] == "a" and "veri" not in router.GUNLUK[-1]
    s.shutdown()


def test_kisisel_gorev_yalniz_dogrulanmis_saglayiciya_gider():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/ok2")
    _siniflar(b=GIZLI)
    assert "".join(router.akis("merhaba", [], sistem="s", kisisel=True)) == "Tamam efendim."
    assert router.SON["saglayici"] == "b" and "/ok" not in SAYAC
    assert router.GUNLUK[-1]["veri"] == {"kisisel": True, "hassas": False, "onay_bekleyen": 0, "engelli": 1}
    s.shutdown()


def test_izinli_saglayici_basarisizsa_dogrulanmamisa_dusulmez():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/yetkisiz")
    _siniflar(b=GIZLI)
    with pytest.raises(router.RouterHatasi):
        "".join(router.akis("merhaba", [], sistem="s", kisisel=True))
    assert "/ok" not in SAYAC
    s.shutdown()


@pytest.mark.parametrize("mod", [None, "blocked", "needs_approval", "bozuk"])
def test_onaysiz_kisisel_gorev_hicbir_istek_gondermez(mod):
    s = _sunucu({"sohbet": ["a"]}, a="/ok")
    _siniflar(a={"kisisel_veri_modu": mod})
    with pytest.raises(router.RouterHatasi, match="veri politikası"):
        "".join(router.akis("merhaba", [], sistem="s", kisisel=True))
    assert SAYAC == {}
    s.shutdown()


def test_rota_disi_yedek_suzgeci_atlatamaz():
    s = _sunucu({"sohbet": []}, a="/ok")          # boş rota: eski davranış eldeki her API'yi dener
    with pytest.raises(router.RouterHatasi, match="veri politikası"):
        "".join(router.akis("merhaba", [], sistem="s", kisisel=True))
    assert SAYAC == {}
    s.shutdown()


def test_always_allow_kisisele_izin_verir_hassasa_vermez():
    s = _sunucu({"sohbet": ["a"]}, a="/ok")
    _siniflar(a={"kisisel_veri_modu": "always_allow"})
    assert "".join(router.akis("merhaba", [], sistem="s", kisisel=True)) == "Tamam efendim."
    with pytest.raises(router.RouterHatasi, match="veri politikası"):
        "".join(router.akis("merhaba", [], sistem="s", hassas=True))
    assert SAYAC["/ok"] == 1
    s.shutdown()


def test_hassas_istek_metinden_otomatik_saptanir_ve_bilinmeyen_saglayiciya_gitmez():
    s = _sunucu({"sohbet": ["a"]}, a="/ok")
    metin = "API anahtarım sk-abcdefghijklmnopqrstuvwxyz123456"
    with pytest.raises(router.RouterHatasi, match="veri politikası"):
        "".join(router.akis(metin, [], sistem="s"))
    assert SAYAC == {}
    assert router.GUNLUK[-1]["veri"]["hassas"] is True
    assert "sk-abcdefghijklmnopqrstuvwxyz123456" not in repr(router.GUNLUK[-1])
    s.shutdown()


def test_hassas_istek_sadece_dogrulanmis_saglayiciya_gidebilir():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/ok2")
    _siniflar(b=GIZLI)
    metin = "API anahtarım sk-abcdefghijklmnopqrstuvwxyz123456"
    assert "".join(router.akis(metin, [], sistem="s")) == "Tamam efendim."
    assert router.SON["saglayici"] == "b" and "/ok" not in SAYAC
    assert router.GUNLUK[-1]["veri"]["hassas"] is True
    assert "sk-abcdefghijklmnopqrstuvwxyz123456" not in repr(router.GUNLUK[-1])
    s.shutdown()


def test_kisisel_veri_onayi_govdeyi_gosterir_ve_yalniz_tek_saglayiciya_gonderir():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/ok2")
    _siniflar(a={"kisisel_veri_modu": "needs_approval"}, b={"kisisel_veri_modu": "needs_approval"})
    onizlemeler, sonuclar = [], []
    onay_id = "a" * 32

    def onayla(preview, _dur):
        onizlemeler.append(preview)
        return onay_id

    cevap = "".join(router.akis(
        "özel görev", [{"role": "assistant", "content": "önceki yanıt"}], sistem="güvenlik istemi",
        kisisel=True, veri_onayla=onayla,
        veri_onay_sonuc=lambda *args: sonuclar.append(args),
    ))
    assert cevap == "Tamam efendim."
    assert len(onizlemeler) == 1 and onizlemeler[0]["provider"] == "a"
    assert onizlemeler[0]["body"] == SENT_BODIES["/ok"][0]
    assert onizlemeler[0]["body"]["messages"] == [
        {"role": "system", "content": "güvenlik istemi"},
        {"role": "assistant", "content": "önceki yanıt"},
        {"role": "user", "content": "özel görev"},
    ]
    assert SAYAC == {"/ok": 1} and "/ok2" not in SAYAC
    assert len(sonuclar) == 1 and sonuclar[0][:2] == (onay_id, "completed")
    s.shutdown()


def test_gonderim_onayi_reddedilirse_saglayiciya_istek_gitmez():
    s = _sunucu({"sohbet": ["a"]}, a="/ok")
    _siniflar(a={"kisisel_veri_modu": "needs_approval"})
    with pytest.raises(router.RouterHatasi, match="kullanıcı onay vermedi"):
        "".join(router.akis(
            "özel görev", [], sistem="s", kisisel=True,
            veri_onayla=lambda *_: None, veri_onay_sonuc=lambda *_: None,
        ))
    assert SAYAC == {}
    s.shutdown()


def test_onaylanan_saglayici_basarisizsa_ikinciye_dusulmez():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/yetkisiz", b="/ok")
    _siniflar(a={"kisisel_veri_modu": "needs_approval"}, b={"kisisel_veri_modu": "needs_approval"})
    sonuc = []
    with pytest.raises(router.RouterHatasi, match="onaylı sağlayıcı hatası"):
        "".join(router.akis(
            "özel görev", [], sistem="s", kisisel=True,
            veri_onayla=lambda *_: "b" * 32,
            veri_onay_sonuc=lambda *args: sonuc.append(args),
        ))
    assert SAYAC == {"/yetkisiz": 1} and "/ok" not in SAYAC
    assert sonuc and sonuc[0][1] == "failed"
    s.shutdown()


def test_saglayici_ayar_degisirse_onay_gecersiz_kalir():
    s = _sunucu({"sohbet": ["a"]}, a="/ok")
    _siniflar(a={"kisisel_veri_modu": "needs_approval"})
    original = router.yapilandirma
    sonuc = []

    def onayla(*_):
        def degisti():
            cfg = original()
            cfg["saglayicilar"]["a"]["model"] = "changed"
            return cfg
        router.yapilandirma = degisti
        return "c" * 32

    with pytest.raises(router.RouterHatasi, match="onay sonrası sağlayıcı ayarı değişti"):
        "".join(router.akis(
            "özel görev", [], sistem="s", kisisel=True, veri_onayla=onayla,
            veri_onay_sonuc=lambda *args: sonuc.append(args),
        ))
    assert SAYAC == {} and sonuc and sonuc[0][1] == "failed"
    s.shutdown()


def test_free_only_ve_veri_politikasi_birlikte_ucretliye_dusmez():
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/ok2")
    _siniflar(a={"maliyet": "free"}, b=dict(GIZLI, maliyet="paid"))
    with pytest.raises(router.RouterHatasi):
        "".join(router.akis("merhaba", [], sistem="s", kisisel=True, model_policy="free_only"))
    assert SAYAC == {}
    s.shutdown()


@pytest.mark.parametrize("denetim", ["0", "1"])
def test_denetimli_akis_bayragi_tasir(monkeypatch, denetim):
    monkeypatch.setenv("EMBER_DENETIM", denetim)
    s = _sunucu({"sohbet": ["a", "b"]}, a="/ok", b="/denetim")
    _siniflar(b=GIZLI)
    "".join(router.akis_denetimli("merhaba", [], sistem="s", kisisel=True))
    assert "/ok" not in SAYAC and SAYAC["/denetim"] >= 1      # yeniden sorma da aynı süzgeçten geçer
    s.shutdown()


@pytest.mark.parametrize("kw", [{"kisisel": None}, {"kisisel": 1}, {"hassas": "evet"}])
def test_bool_olmayan_veri_bayragi_reddedilir(kw):
    s = _sunucu({"sohbet": ["a"]}, a="/ok")
    with pytest.raises(ValueError):
        "".join(router.akis("merhaba", [], sistem="s", **kw))
    assert SAYAC == {}
    s.shutdown()
