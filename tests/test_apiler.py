# -*- coding: utf-8 -*-
"""API deposu: sınırsız ekle/çıkar, en az bir API kuralı, taşıma ve router ile bağlantı.  python -m pytest test_apiler.py"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apiler  # noqa: E402
import router  # noqa: E402

ADRES = "https://api.groq.com/openai/v1/chat/completions"


@pytest.fixture(autouse=True)
def bos_depo(tmp_path, monkeypatch):
    monkeypatch.setattr(apiler, "DOSYA", tmp_path / "data" / "apiler.json")
    monkeypatch.setattr(apiler, "GENEL_VERI_AYARI", tmp_path / "data" / "veri_ayari.json")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    router.SOGUMA.clear()
    router.DURUM.clear()


def _ekle(ad="A", model="m", anahtar="k" * 20, **ek):
    return apiler.ekle({"ad": ad, "adres": ADRES, "model": model, "anahtar": anahtar, **ek}, dene=False)


def test_bos_depoda_api_yok():
    assert apiler.tum() == [] and not apiler.var_mi()


def test_openrouter_model_katalogu_free_metadata_and_dynamic_router(monkeypatch):
    from io import BytesIO
    payload = {"data": [
        {"id": "example/free", "owned_by": "example", "pricing": {"prompt": "0", "completion": "0"},
         "context_length": 32768, "supported_parameters": ["tools"]},
        {"id": "example/paid", "pricing": {"prompt": "0.1", "completion": "0.2"}},
        {"id": "example/unknown", "supported_parameters": []},
    ]}

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps(payload).encode()

    monkeypatch.setattr(apiler.urllib.request, "urlopen", lambda *a, **k: Response())
    models = apiler.model_listesi("https://openrouter.ai/api/v1/chat/completions", "key")
    by_id = {x["id"]: x for x in models}
    assert models[0]["id"] == "openrouter/free" and models[0]["dinamik"] is True
    assert by_id["example/free"]["ucretsiz"] is True
    assert by_id["example/free"]["baglam"] == 32768
    assert by_id["example/free"]["tools"] is True
    assert "tools" in by_id["example/free"]["yetenekler"]
    assert by_id["example/paid"]["ucretsiz"] is False
    assert by_id["example/paid"]["tools"] is None
    assert by_id["example/unknown"]["ucretsiz"] is None
    assert by_id["example/unknown"]["tools"] is False


def test_model_fiyat_metaverisi_diger_providerda_ucretsiz_garanti_etmez(monkeypatch):
    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"data": [{"id": "model", "pricing": {"prompt": "0", "completion": "0"}}]}).encode()

    monkeypatch.setattr(apiler.urllib.request, "urlopen", lambda *a, **k: Response())
    models = apiler.model_listesi("https://api.example.com/v1/chat/completions", "key")
    assert models == [{"id": "model", "sahip": "", "ucretsiz": None, "fiyat_girdi": 0.0,
                       "fiyat_cikti": 0.0, "baglam": None, "tools": None, "yetenekler": []}]


def test_anahtarsiz_uzak_api_calismaya_hazir_sayilmaz():
    apiler.DOSYA.parent.mkdir(parents=True, exist_ok=True)
    apiler.DOSYA.write_text(json.dumps([{
        "id": "blank001", "ad": "Groq", "adres": ADRES, "model": "m",
        "anahtar": "", "aktif": True, "kapsam": "hepsi"
    }]), encoding="utf-8")
    assert not apiler.var_mi()


def test_sinirsiz_ekleme_ve_sira():
    for i in range(25):
        _ekle(ad=f"api{i}")
    assert [e["ad"] for e in apiler.tum()][:3] == ["api0", "api1", "api2"] and len(apiler.tum()) == 25
    assert apiler.var_mi()


def test_son_api_silinemez_ama_digerleri_silinir():
    a, b = _ekle("a"), _ekle("b")
    apiler.sil(a["id"])
    with pytest.raises(apiler.ApiHatasi):
        apiler.sil(b["id"])
    assert [e["ad"] for e in apiler.tum()] == ["b"]


def test_son_aktif_api_kapatilamaz():
    a, b = _ekle("a"), _ekle("b")
    apiler.aktif_yap(a["id"], False)
    with pytest.raises(apiler.ApiHatasi):
        apiler.aktif_yap(b["id"], False)
    with pytest.raises(apiler.ApiHatasi):          # kapalı olan kalırsa silinen aktif de son sayılır
        apiler.sil(b["id"])
    assert [e["ad"] for e in apiler.aktifler()] == ["b"]
    apiler.aktif_yap(a["id"], True)
    apiler.sil(b["id"])
    assert [e["ad"] for e in apiler.tum()] == ["a"]


def test_maliyet_sinifi_dogrulanmadan_free_olmaz_ve_router_cfgye_gider():
    api = _ekle("belirsiz")
    assert api["maliyet"] == "unknown"
    assert apiler.router_ayari()["saglayicilar"][api["id"]]["maliyet"] == "unknown"
    apiler.guncelle(api["id"], {"maliyet": "free"}, dene=False)
    assert apiler.router_ayari()["saglayicilar"][api["id"]]["maliyet"] == "free"
    with pytest.raises(apiler.ApiHatasi, match="Maliyet"):
        apiler.guncelle(api["id"], {"maliyet": "maybe"}, dene=False)


def test_genel_kisisel_veri_modu_fail_closed_dosya_deposu():
    assert apiler.genel_kisisel_veri_modu() == "blocked"
    assert apiler.genel_kisisel_veri_modu_yaz("always_allow") == "always_allow"
    assert apiler.genel_kisisel_veri_modu() == "always_allow"
    apiler.GENEL_VERI_AYARI.write_text("bozuk", encoding="utf-8")
    assert apiler.genel_kisisel_veri_modu() == "blocked"
    with pytest.raises(apiler.ApiHatasi):
        apiler.genel_kisisel_veri_modu_yaz("invalid")


def test_secili_model_katalog_metadata_router_ayarina_kalici_gecer():
    meta = {"ucretsiz": True, "fiyat_girdi": 0, "fiyat_cikti": 0, "tools": False,
            "baglam": "32768", "yetenekler": ["text", "tools", "tools"]}
    api = _ekle("catalog", model_meta=meta)
    assert api["model_meta"] == {"ucretsiz": True, "fiyat_girdi": 0.0, "fiyat_cikti": 0.0,
                                 "baglam": 32768, "tools": False, "yetenekler": ["text", "tools"]}
    assert apiler.router_ayari()["saglayicilar"][api["id"]]["model_meta"] == api["model_meta"]
    apiler.guncelle(api["id"], {"model": "different-model"}, dene=False)
    assert apiler.tum()[0]["model_meta"] == {}


@pytest.mark.parametrize("meta", [
    {"ucretsiz": "true"}, {"fiyat_girdi": -0.01}, {"fiyat_cikti": float("inf")},
    {"baglam": 0}, {"tools": "false"}, {"yetenekler": "tools"},
])
def test_model_katalog_metadata_sinirlanir(meta):
    with pytest.raises(apiler.ApiHatasi, match="metadata"):
        _ekle("bad metadata", model_meta=meta)


def test_tasi_onceligi_degistirir():
    a, b, c = _ekle("a"), _ekle("b"), _ekle("c")
    apiler.tasi(c["id"], -1)
    apiler.tasi(a["id"], -1)                      # zaten başta, değişmez
    assert [e["ad"] for e in apiler.tum()] == ["a", "c", "b"]
    assert list(router.yapilandirma()["rotalar"]["sohbet"]) == [a["id"], c["id"], b["id"]]


def test_dogrulama():
    for kotu in ({"adres": "ftp://x", "model": "m", "anahtar": "k" * 20},
                 {"adres": ADRES, "model": "", "anahtar": "k" * 20},
                 {"adres": ADRES, "model": "m", "anahtar": ""},
                 {"adres": ADRES, "model": "m", "anahtar": "a b"},
                 {"adres": ADRES, "model": "m", "anahtar": "k" * 20, "kapsam": "x"}):
        with pytest.raises(apiler.ApiHatasi):
            apiler.ekle(kotu, dene=False)
    yerel = apiler.ekle({"adres": "http://localhost:11434/v1/chat/completions", "model": "m"}, dene=False)
    assert yerel["anahtar"] == "" and router.yapilandirma()["saglayicilar"][yerel["id"]]["yerel"]


def test_guncelle_bos_anahtar_eskisini_korur():
    a = _ekle("a", anahtar="eski-anahtar-123")
    apiler.guncelle(a["id"], {"model": "yeni", "anahtar": ""}, dene=False)
    e = apiler.tum()[0]
    assert e["model"] == "yeni" and e["anahtar"] == "eski-anahtar-123"
    apiler.guncelle(a["id"], {"anahtar": "yeni-anahtar-456"}, dene=False)
    assert apiler.tum()[0]["anahtar"] == "yeni-anahtar-456"


def test_kapsam_sohbet_kod_rotasina_girmez_ama_tek_api_ise_calisir():
    k = _ekle("kucuk", kapsam="sohbet")
    r = router.yapilandirma()["rotalar"]
    assert r["kod"] == [] and r["sohbet"] == [k["id"]]
    b = _ekle("buyuk")
    r = router.yapilandirma()["rotalar"]
    assert r["kod"] == [b["id"]] and r["sohbet"] == [k["id"], b["id"]]


def test_eski_env_kurulumu_tasinir(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_" + "x" * 30)
    liste = apiler.tum()
    assert [e["kapsam"] for e in liste] == ["hepsi", "sohbet"] and liste[0]["anahtar"].startswith("gsk_")
    assert apiler.DOSYA.exists()
    apiler.sil(liste[1]["id"])                     # taşıma bir kez olur, silinen geri gelmez
    assert len(apiler.tum()) == 1


def test_maske_anahtari_gostermez():
    assert apiler.maske("gsk_abcdefghijklmnop") == "gsk_…mnop" and apiler.maske("") == "anahtarsız"


def test_api_anahtari_jsona_duz_metin_yazilmaz():
    secret = "super-secret-test-token-123456"
    api = _ekle("guvenli", anahtar=secret)
    kayit = apiler.DOSYA.read_text(encoding="utf-8")
    assert secret not in kayit
    assert "secret_ref" in kayit
    assert apiler.tum()[0]["anahtar"] == secret
    assert api["id"] == apiler.tum()[0]["id"]


def test_eski_duz_metin_api_anahtari_ilk_okumada_keyringe_tasinir():
    secret = "legacy-secret-test-token-987654"
    apiler.DOSYA.parent.mkdir(parents=True, exist_ok=True)
    apiler.DOSYA.write_text(json.dumps([{
        "id": "legacy01", "ad": "Eski", "adres": ADRES, "model": "m",
        "anahtar": secret, "aktif": True, "kapsam": "hepsi"
    }]), encoding="utf-8")
    assert apiler.tum()[0]["anahtar"] == secret
    assert secret not in apiler.DOSYA.read_text(encoding="utf-8")


def test_keyring_yoksa_yeni_anahtar_duz_metin_yazilmaz(monkeypatch):
    monkeypatch.setattr(apiler, "_keyring", None)
    with pytest.raises(apiler.ApiHatasi, match="güvenli saklayamıyorum"):
        _ekle("keyring-yok", anahtar="no-plaintext-fallback-token")
    assert not apiler.DOSYA.exists()


def test_dosya_bozuksa_cokmez():
    apiler.DOSYA.parent.mkdir(exist_ok=True)
    apiler.DOSYA.write_text("{bozuk", encoding="utf-8")
    assert apiler.tum() == [] and not apiler.var_mi()


# ---- router, depodan gelen gerçek yapılandırmayla (sahte sunucu)
class Sahte(BaseHTTPRequestHandler):
    gelen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        govde = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        Sahte.gelen.append((self.path, self.headers.get("Authorization"), govde))
        if self.path == "/bozuk":
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"error":{"message":"bad key"}}')
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for p in ("Tamam", " efendim."):
            self.wfile.write(("data: " + json.dumps({"choices": [{"delta": {"content": p}}]}) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


@pytest.fixture
def sunucu():
    Sahte.gelen.clear()
    s = HTTPServer(("127.0.0.1", 0), Sahte)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


def test_router_depodaki_apiyle_calisir_ve_bozuk_olandan_yedege_gecer(sunucu):
    bozuk = apiler.ekle({"ad": "bozuk", "adres": sunucu + "/bozuk", "model": "m1", "anahtar": "k" * 20}, dene=False)
    iyi = apiler.ekle({"ad": "iyi", "adres": sunucu + "/ok", "model": "m2", "anahtar": "s" * 20}, dene=False)
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert router.SON["saglayici"] == "iyi"
    assert router.DURUM[bozuk["id"]]["kod"] == 401 and router.DURUM[iyi["id"]]["tamam"]
    yol, yetki, govde = Sahte.gelen[-1]
    assert yol == "/ok" and yetki == "Bearer " + "s" * 20 and govde["model"] == "m2"
    assert "max_tokens" in govde and "max_completion_tokens" not in govde   # groq/openai dışı adres


def test_anahtarsiz_yerel_api_calisir(sunucu):
    apiler.ekle({"adres": sunucu + "/ok", "model": "yerel"}, dene=False)
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert Sahte.gelen[-1][1] is None


def test_yalniz_sohbet_kapsamli_tek_api_kodda_da_calisir(sunucu):
    apiler.ekle({"adres": sunucu + "/ok", "model": "k", "anahtar": "k" * 20, "kapsam": "sohbet"}, dene=False)
    assert "".join(router.akis("Python'da hesap makinesi yaz", [], sistem="s")) == "Tamam efendim."


def test_dene_et_gercek_istekle(sunucu):
    ok, mesaj = apiler.dene_et({"adres": sunucu + "/bozuk", "model": "m", "anahtar": "k" * 20})
    assert not ok and "reddedildi" in mesaj
    with pytest.raises(apiler.ApiHatasi) as h:
        apiler.ekle({"adres": sunucu + "/bozuk", "model": "m", "anahtar": "k" * 20})   # dene=True
    assert h.value.dene and apiler.tum() == []


# ---- veri sınıfı ve kişisel veri modu alanları (7B.2b)
def _cfg(api):
    return apiler.router_ayari()["saglayicilar"][api["id"]]


def test_veri_alanlari_varsayilan_kayit_ve_router_cfg():
    api = _ekle()
    assert _cfg(api)["veri_sinifi"] == "bilinmiyor" and _cfg(api)["kisisel_veri_modu"] is None
    apiler.guncelle(api["id"], {"veri_sinifi": "dogrulanmis_gizli", "kisisel_veri_modu": "needs_approval"},
                    dene=False)
    apiler.guncelle(api["id"], {"ad": "yeni ad"}, dene=False)           # ilgisiz güncelleme korur
    assert _cfg(api)["veri_sinifi"] == "dogrulanmis_gizli"
    assert _cfg(api)["kisisel_veri_modu"] == "needs_approval"
    apiler.guncelle(api["id"], {"kisisel_veri_modu": ""}, dene=False)   # boş: genel varsayılan
    assert _cfg(api)["kisisel_veri_modu"] is None


@pytest.mark.parametrize("degisen", [{"model": "baska"}, {"adres": "https://api.example.com/v1/chat/completions"}])
def test_adres_ya_da_model_degisince_veri_izni_devredilmez(degisen):
    api = _ekle(veri_sinifi="dogrulanmis_gizli", kisisel_veri_modu="always_allow")
    apiler.guncelle(api["id"], degisen, dene=False)
    assert _cfg(api)["veri_sinifi"] == "bilinmiyor" and _cfg(api)["kisisel_veri_modu"] is None


@pytest.mark.parametrize("alan", [{"veri_sinifi": "gizli"}, {"veri_sinifi": None},
                                  {"kisisel_veri_modu": "allow"}, {"kisisel_veri_modu": 0}])
def test_gecersiz_veri_alani_reddedilir(alan):
    with pytest.raises(apiler.ApiHatasi):
        _ekle(**alan)
    assert apiler.tum() == []


def test_dosyadaki_bozuk_veri_alani_siki_okunur():
    api = _ekle()
    liste = json.loads(apiler.DOSYA.read_text(encoding="utf-8"))
    liste[0].update(veri_sinifi="cok_gizli", kisisel_veri_modu="serbest")
    apiler.DOSYA.write_text(json.dumps(liste), encoding="utf-8")
    assert _cfg(api)["veri_sinifi"] == "bilinmiyor"
    apiler.guncelle(api["id"], {"ad": "x"}, dene=False)
    assert _cfg(api)["veri_sinifi"] == "bilinmiyor" and _cfg(api)["kisisel_veri_modu"] == "blocked"
