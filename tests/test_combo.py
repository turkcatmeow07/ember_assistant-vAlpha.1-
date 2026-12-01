# -*- coding: utf-8 -*-
"""Combo deposu, sıralama stratejileri, döngü koruması ve router ile bağlantı (ağ gerekmez):  python -m pytest test_combo.py"""
import json
import os
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apiler  # noqa: E402
import combo  # noqa: E402
import router  # noqa: E402

ADRES = "https://api.groq.com/openai/v1/chat/completions"


@pytest.fixture(autouse=True)
def bos_depolar(tmp_path, monkeypatch):
    monkeypatch.setattr(apiler, "DOSYA", tmp_path / "data" / "apiler.json")
    monkeypatch.setattr(combo, "DOSYA", tmp_path / "data" / "combolar.json")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(router, "yapilandirma", router.yapilandirma)
    router.SOGUMA.clear()
    router.SOGUMA_NEDEN.clear()
    router.DURUM.clear()
    router.GUNLUK.clear()
    combo.SAYAC.clear()


def _api(ad, **ek):
    return apiler.ekle({"ad": ad, "adres": ADRES, "model": "m", "anahtar": "k" * 20, **ek}, dene=False)


def _dugum(*kimlikler, tip="api"):
    return [{"tip": tip, "id": k} for k in kimlikler]


# ---------------------------------------------------------------- depo ve doğrulama
def test_bos_depoda_combo_yok_ve_rota_eski_davranisa_doner():
    assert combo.tum() == {"combolar": [], "rotalar": {"sohbet": None, "kod": None, "duygusal": None}}
    a = _api("a")
    assert combo.rota("sohbet", apiler.router_ayari()) == (None, None)
    assert combo.sirala("yok") == [] and a


def test_ekle_guncelle_sil_ve_ad_tekrari():
    a, b = _api("a"), _api("b")
    c = combo.ekle({"ad": "Güçlü", "strateji": "fallback", "dugumler": _dugum(a["id"], b["id"])})
    assert [d["agirlik"] for d in c["dugumler"]] == [1, 1]
    with pytest.raises(combo.ComboHatasi):
        combo.ekle({"ad": "güçlü", "dugumler": []})                      # büyük/küçük harf farkı sayılmaz
    combo.guncelle(c["id"], {"ad": "Güçlü", "strateji": "weighted", "dugumler": _dugum(b["id"])})
    assert combo.tum()["combolar"][0]["strateji"] == "weighted"
    combo.sil(c["id"])
    assert combo.tum()["combolar"] == []


@pytest.mark.parametrize("kotu", [
    {"ad": "", "dugumler": []},
    {"ad": "x" * 41, "dugumler": []},
    {"ad": "x", "strateji": "sticky", "dugumler": []},
    {"ad": "x", "dugumler": [{"tip": "api", "id": "yok"}]},
    {"ad": "x", "dugumler": [{"tip": "model", "id": "1"}]},
    {"ad": "x", "dugumler": "liste değil"},
])
def test_dogrulama_kotu_girdileri_reddeder(kotu):
    with pytest.raises(combo.ComboHatasi):
        combo.ekle(kotu)


def test_agirlik_siniri_ve_ayni_dugum_iki_kez():
    a = _api("a")
    with pytest.raises(combo.ComboHatasi):
        combo.ekle({"ad": "x", "dugumler": [{"tip": "api", "id": a["id"], "agirlik": 0}]})
    with pytest.raises(combo.ComboHatasi):
        combo.ekle({"ad": "x", "dugumler": [{"tip": "api", "id": a["id"], "agirlik": 101}]})
    with pytest.raises(combo.ComboHatasi):
        combo.ekle({"ad": "x", "dugumler": _dugum(a["id"], a["id"])})


def test_dongu_kaydedilirken_yakalanir():
    a = _api("a")
    x = combo.ekle({"ad": "X", "dugumler": _dugum(a["id"])})
    y = combo.ekle({"ad": "Y", "dugumler": _dugum(x["id"], tip="combo")})
    with pytest.raises(combo.ComboHatasi) as h:                           # X → Y → X
        combo.guncelle(x["id"], {"ad": "X", "dugumler": _dugum(y["id"], tip="combo")})
    assert "Döngü" in str(h.value)
    with pytest.raises(combo.ComboHatasi):                                # kendini içeremez
        combo.guncelle(x["id"], {"ad": "X", "dugumler": _dugum(x["id"], tip="combo")})
    assert combo.tum()["combolar"][0]["dugumler"][0]["tip"] == "api"     # reddedilen değişiklik yazılmadı


def test_derinlik_siniri():
    a = _api("a")
    onceki = combo.ekle({"ad": "c0", "dugumler": _dugum(a["id"])})
    for i in range(1, combo.MAX_DERINLIK):
        onceki = combo.ekle({"ad": f"c{i}", "dugumler": _dugum(onceki["id"], tip="combo")})
    with pytest.raises(combo.ComboHatasi) as h:
        combo.ekle({"ad": "fazla", "dugumler": _dugum(onceki["id"], tip="combo")})
    assert "iç içe" in str(h.value)


def test_calisirken_bozuk_dosyadaki_dongu_sonsuz_donmez():
    a = _api("a")
    durum = {"combolar": [
        {"id": "x", "ad": "X", "strateji": "fallback", "dugumler": [{"tip": "combo", "id": "y", "agirlik": 1},
                                                                   {"tip": "api", "id": a["id"], "agirlik": 1}]},
        {"id": "y", "ad": "Y", "strateji": "fallback", "dugumler": [{"tip": "combo", "id": "x", "agirlik": 1}]},
    ], "rotalar": {"sohbet": "x", "kod": None, "duygusal": None}}
    combo.DOSYA.parent.mkdir(exist_ok=True)
    combo.DOSYA.write_text(json.dumps(durum), encoding="utf-8")
    assert combo.sirala("x") == [a["id"]]


def test_bozuk_dosya_cokmez():
    combo.DOSYA.parent.mkdir(exist_ok=True)
    combo.DOSYA.write_text("{bozuk", encoding="utf-8")
    assert combo.tum()["combolar"] == []


def test_sil_kullanilan_combo_reddedilir_baglanti_kalkar_api_silinince_dugum_temizlenir():
    a, b = _api("a"), _api("b")
    ic = combo.ekle({"ad": "ic", "dugumler": _dugum(a["id"], b["id"])})
    dis = combo.ekle({"ad": "dis", "dugumler": _dugum(ic["id"], tip="combo")})
    with pytest.raises(combo.ComboHatasi):
        combo.sil(ic["id"])                                               # dış combo kullanıyor
    combo.rota_ata("kod", dis["id"])
    combo.sil(dis["id"])
    assert combo.tum()["rotalar"]["kod"] is None                          # bağlantı kendiliğinden kalktı
    apiler.sil(a["id"])
    combo.api_sil(a["id"])
    assert [d["id"] for d in combo.tum()["combolar"][0]["dugumler"]] == [b["id"]]


def test_rota_ata_bos_combo_ve_bilinmeyen_sinif():
    c = combo.ekle({"ad": "bos", "dugumler": []})
    with pytest.raises(combo.ComboHatasi):
        combo.rota_ata("sohbet", c["id"])
    with pytest.raises(combo.ComboHatasi):
        combo.rota_ata("sticky", None)


# ---------------------------------------------------------------- stratejiler
def test_fallback_yazilan_sirayi_korur_ve_ic_ice_acilir():
    a, b, c = _api("a"), _api("b"), _api("c")
    ic = combo.ekle({"ad": "ic", "dugumler": _dugum(b["id"], c["id"])})
    dis = combo.ekle({"ad": "dis", "dugumler": [{"tip": "api", "id": a["id"]}, {"tip": "combo", "id": ic["id"]},
                                                  {"tip": "api", "id": b["id"]}]})
    assert combo.sirala(dis["id"]) == [a["id"], b["id"], c["id"]]        # b iki kez geçse de bir kez


def test_round_robin_her_istekte_baslangic_kayar():
    a, b, c = _api("a"), _api("b"), _api("c")
    k = combo.ekle({"ad": "rr", "strateji": "round_robin", "dugumler": _dugum(a["id"], b["id"], c["id"])})
    ilkler = [combo.sirala(k["id"])[0] for _ in range(6)]
    assert ilkler == [a["id"], b["id"], c["id"]] * 2
    assert sorted(combo.sirala(k["id"])) == sorted([a["id"], b["id"], c["id"]])     # kimse düşmez, yalnız kayar


def test_weighted_agirliga_gore_dagilir_ve_hepsini_icerir():
    a, b = _api("a"), _api("b")
    k = combo.ekle({"ad": "w", "strateji": "weighted",
                    "dugumler": [{"tip": "api", "id": a["id"], "agirlik": 90}, {"tip": "api", "id": b["id"], "agirlik": 10}]})
    rng = random.Random(7)
    ilkler = [combo.sirala(k["id"], rng=rng)[0] for _ in range(2000)]
    oran = ilkler.count(a["id"]) / len(ilkler)
    assert 0.86 < oran < 0.94
    assert sorted(combo.sirala(k["id"], rng=rng)) == sorted([a["id"], b["id"]])


def test_free_first_known_free_apis_first_then_keeps_fallback_order():
    belirsiz = _api("belirsiz")
    ucretsiz_a = _api("ücretsiz A", maliyet="free")
    ucretli = _api("ücretli", maliyet="paid")
    ucretsiz_b = _api("ücretsiz B", maliyet="free")
    k = combo.ekle({"ad": "free-first", "strateji": "free_first",
                    "dugumler": _dugum(belirsiz["id"], ucretsiz_a["id"], ucretli["id"], ucretsiz_b["id"])})
    combo.rota_ata("sohbet", k["id"])
    assert combo.rota("sohbet", apiler.router_ayari()) == (
        [ucretsiz_a["id"], ucretsiz_b["id"], belirsiz["id"], ucretli["id"]], "free-first")


def test_free_first_nested_combo_sorts_only_its_own_branch():
    belirsiz, ucretsiz, ucretli = _api("belirsiz"), _api("ücretsiz", maliyet="free"), _api("ücretli", maliyet="paid")
    ic = combo.ekle({"ad": "free-first iç", "strateji": "free_first",
                     "dugumler": _dugum(belirsiz["id"], ucretsiz["id"], ucretli["id"])})
    dis = combo.ekle({"ad": "dış", "dugumler": [{"tip": "api", "id": ucretli["id"]},
                                                  {"tip": "combo", "id": ic["id"]}]})
    assert combo.sirala(dis["id"]) == [ucretli["id"], ucretsiz["id"], belirsiz["id"]]


def test_global_auto_route_prioritizes_free_without_requiring_combo():
    belirsiz = _api("belirsiz")
    ucretli = _api("ücretli", maliyet="paid")
    ucretsiz = _api("ücretsiz", maliyet="free")
    combo.rota_ata("sohbet", combo.OTOMATIK_UCRETSIZ_ONCE)
    assert combo.rota("sohbet", apiler.router_ayari()) == (
        [ucretsiz["id"], belirsiz["id"], ucretli["id"]], "Otomatik (ücretsiz önce)")


def test_global_auto_route_keeps_chat_only_provider_out_of_code():
    sohbet_yedek = _api("sohbet yedek", kapsam="sohbet", maliyet="free")
    kod_api = _api("kod API", maliyet="paid")
    combo.rota_ata("kod", combo.OTOMATIK_UCRETSIZ_ONCE)
    assert combo.rota("kod", apiler.router_ayari()) == ([kod_api["id"]], "Otomatik (ücretsiz önce)")
    assert sohbet_yedek["id"] not in combo.rota("kod", apiler.router_ayari())[0]


def test_free_only_auto_route_never_includes_unknown_or_paid_models():
    unknown = _api("unknown")
    paid = _api("paid", maliyet="paid")
    free = _api("free", maliyet="free")
    combo.rota_ata("sohbet", combo.OTOMATIK_UCRETSIZ_YALNIZCA)
    assert combo.rota("sohbet", apiler.router_ayari()) == (
        [free["id"]], combo.OTOMATIK_UCRETSIZ_YALNIZCA_AD)
    apiler.aktif_yap(free["id"], False)
    assert combo.rota("sohbet", apiler.router_ayari()) == (
        [], combo.OTOMATIK_UCRETSIZ_YALNIZCA_AD)
    assert unknown["id"] not in combo.rota("sohbet", apiler.router_ayari())[0]
    assert paid["id"] not in combo.rota("sohbet", apiler.router_ayari())[0]


def test_router_free_only_empty_does_not_fall_back_to_paid_provider(monkeypatch):
    paid = _api("paid", maliyet="paid")
    combo.rota_ata("sohbet", combo.OTOMATIK_UCRETSIZ_YALNIZCA)
    called = []

    def fake_provider(*args):
        called.append(args[0]["id"])
        yield "unexpected"

    monkeypatch.setattr(router, "_akit", fake_provider)
    with pytest.raises(router.RouterHatasi, match="free olarak işaretlenmiş model yok"):
        list(router._akis_ic("Merhaba", []))
    assert paid["id"] not in called and called == []


def test_router_free_only_failure_does_not_try_paid_fallback(monkeypatch):
    paid = _api("paid", maliyet="paid")
    free = _api("free", maliyet="free")
    combo.rota_ata("sohbet", combo.OTOMATIK_UCRETSIZ_YALNIZCA)
    called = []

    def failing_provider(s, *args):
        called.append(s["id"])
        raise router.RouterHatasi(500, "offline")
        yield "unreachable"

    monkeypatch.setattr(router, "_akit", failing_provider)
    with pytest.raises(router.RouterHatasi):
        list(router._akis_ic("Merhaba", []))
    assert called and set(called) == {free["id"]}
    assert paid["id"] not in called


def test_agent_free_first_policy_overrides_route_order_for_one_run(monkeypatch):
    paid = _api("paid", maliyet="paid")
    unknown = _api("unknown", maliyet="unknown")
    free = _api("free", maliyet="free")
    k = combo.ekle({"ad": "manual order", "dugumler": _dugum(paid["id"], unknown["id"], free["id"])})
    combo.rota_ata("sohbet", k["id"])
    called = []

    def provider(s, *args):
        called.append(s["id"])
        yield "ok"

    monkeypatch.setattr(router, "_akit", provider)
    assert list(router._akis_ic("Agent task", [], model_policy="free_first")) == ["ok"]
    assert called == [free["id"]]


def test_agent_free_only_policy_never_uses_unknown_or_paid_fallback(monkeypatch):
    paid = _api("paid", maliyet="paid")
    unknown = _api("unknown", maliyet="unknown")
    free = _api("free", maliyet="free")
    k = combo.ekle({"ad": "manual order", "dugumler": _dugum(paid["id"], unknown["id"], free["id"])})
    combo.rota_ata("sohbet", k["id"])
    called = []

    def failing_provider(s, *args):
        called.append(s["id"])
        raise router.RouterHatasi(500, "offline")
        yield "unreachable"

    monkeypatch.setattr(router, "_akit", failing_provider)
    with pytest.raises(router.RouterHatasi):
        list(router._akis_ic("Agent task", [], model_policy="free_only"))
    assert called == [free["id"]]


def test_router_skips_only_models_known_to_lack_tools(monkeypatch):
    no_tools = _api("no-tools", model_meta={"tools": False})
    tools = _api("tools", model_meta={"tools": True})
    unknown = _api("unknown-tools")
    k = combo.ekle({"ad": "tool route", "dugumler": _dugum(no_tools["id"], tools["id"], unknown["id"])})
    combo.rota_ata("sohbet", k["id"])
    called = []

    def fake_tools(s, *args, **kwargs):
        called.append(s["id"])
        yield "ok"

    monkeypatch.setattr(router, "_akit_arac", fake_tools)
    assert list(router._akis_ic("web'de bunu ara", [], arac=True)) == ["ok"]
    assert called == [tools["id"]]


def test_router_sizes_history_for_each_fallback_model(monkeypatch):
    small = _api("small-context", model_meta={"baglam": 2048})
    large = _api("large-context", model_meta={"baglam": 32768})
    seen = []

    def provider(s, system, history, message, max_token, dur):
        seen.append((s["id"], sum(len(x["content"]) for x in history)))
        if s["id"] == small["id"]:
            raise router.RouterHatasi(500, "small model unavailable")
        yield "ok"

    monkeypatch.setattr(router, "_akit", provider)
    history = [
        {"role": "user", "content": "a" * 5000},
        {"role": "assistant", "content": "b" * 5000},
    ]
    assert list(router._akis_ic("current", history, sistem="system", arac=False)) == ["ok"]
    assert seen[0][0] == small["id"] and seen[1][0] == large["id"]
    assert seen[0][1] < seen[1][1] <= router.GECMIS_MAX_KARAKTER


# ---------------------------------------------------------------- rota: güvenlik ve geri dönüş
def test_sohbet_kapsamli_api_combo_icinde_olsa_da_kod_ve_duygusala_girmez():
    kucuk, buyuk = _api("kucuk", kapsam="sohbet"), _api("buyuk")
    k = combo.ekle({"ad": "karma", "dugumler": _dugum(kucuk["id"], buyuk["id"])})
    for s in combo.SINIFLAR:
        combo.rota_ata(s, k["id"])
    cfg = apiler.router_ayari()
    assert combo.rota("sohbet", cfg) == ([kucuk["id"], buyuk["id"]], "karma")
    assert combo.rota("kod", cfg) == ([buyuk["id"]], "karma")
    assert combo.rota("duygusal", cfg) == ([buyuk["id"]], "karma")


def test_combo_kullanilabilir_api_cikarmazsa_eski_davranisa_doner():
    kucuk, buyuk = _api("kucuk", kapsam="sohbet"), _api("buyuk")
    k = combo.ekle({"ad": "yalniz-kucuk", "dugumler": _dugum(kucuk["id"])})
    combo.rota_ata("kod", k["id"])
    assert combo.rota("kod", apiler.router_ayari()) == (None, None)       # kod için hiçbiri kalmadı
    assert router.yapilandirma()["rotalar"]["kod"] == [buyuk["id"]]       # router eski sırayı kullanır


def test_kapali_api_rotaya_girmez():
    a, b = _api("a"), _api("b")
    k = combo.ekle({"ad": "k", "dugumler": _dugum(a["id"], b["id"])})
    combo.rota_ata("sohbet", k["id"])
    apiler.aktif_yap(a["id"], False)
    assert combo.rota("sohbet", apiler.router_ayari()) == ([b["id"]], "k")


def test_gorunum_adlari_ve_silinmis_dugumu_gosterir():
    a, b = _api("a"), _api("b")
    k = combo.ekle({"ad": "k", "dugumler": _dugum(a["id"], b["id"])})
    combo.rota_ata("kod", k["id"])
    apiler.sil(b["id"])                                                    # combo'ya haber verilmedi: görünüm yine de çöker mi?
    g = combo.gorunum()["combolar"][0]
    assert g["kullanan"] == ["kod"]
    assert [(d["ad"], d["yok"]) for d in g["dugumler"]] == [("a", False), ("(silinmiş)", True)]


# ---------------------------------------------------------------- router ile birlikte (sahte sunucu)
class Sahte(BaseHTTPRequestHandler):
    gelen = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        Sahte.gelen.append(self.path)
        if self.path == "/limit":
            self.send_response(429)
            self.send_header("retry-after", "40")
            self.end_headers()
            return
        if self.path == "/coktu":
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b'{"error":"down"}')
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


def _yerel(sunucu, ad, yol):
    return apiler.ekle({"ad": ad, "adres": sunucu + yol, "model": "m-" + ad, "anahtar": "k" * 20}, dene=False)


def test_router_combo_sirasini_kullanir_ve_gunluge_yazar(sunucu):
    a, b = _yerel(sunucu, "ilk", "/ok1"), _yerel(sunucu, "ikinci", "/ok2")
    k = combo.ekle({"ad": "ters", "dugumler": _dugum(b["id"], a["id"])})  # API sırasının tersi
    combo.rota_ata("sohbet", k["id"])
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert Sahte.gelen == ["/ok2"] and router.SON["saglayici"] == "ikinci"
    kayit = router.gunluk_gorunum()[0]
    assert kayit["combo"] == "ters" and kayit["tamam"] and kayit["yol"][0]["ad"] == "ikinci" and kayit["ilk_ms"] is not None


def test_router_combosuz_eski_sirayi_kullanir_ve_gunlukte_belirtir(sunucu):
    _yerel(sunucu, "ilk", "/ok1")
    _yerel(sunucu, "ikinci", "/ok2")
    "".join(router.akis("merhaba", [], sistem="s"))
    assert Sahte.gelen == ["/ok1"] and router.gunluk_gorunum()[0]["combo"] == "API sırası"


def test_combo_limit_yiyeni_atlar_ve_yol_gunlukte_gorunur(sunucu):
    a, b = _yerel(sunucu, "dolu", "/limit"), _yerel(sunucu, "saglam", "/ok")
    k = combo.ekle({"ad": "f", "dugumler": _dugum(a["id"], b["id"])})
    combo.rota_ata("sohbet", k["id"])
    "".join(router.akis("merhaba", [], sistem="s"))
    yol = [(y["ad"], y["sonuc"], y["kod"]) for y in router.gunluk_gorunum()[0]["yol"]]
    assert yol == [("dolu", "hata", 429), ("saglam", "tamam", 200)]
    "".join(router.akis("yine", [], sistem="s"))
    assert Sahte.gelen.count("/limit") == 1                                # ikinci istekte soğuyan atlandı
    assert [y["sonuc"] for y in router.gunluk_gorunum()[0]["yol"]] == ["soğuyor", "tamam"]


def test_5xx_kisa_sogutur_olu_saglayiciya_tekrar_gitmez(sunucu):
    a, b = _yerel(sunucu, "coken", "/coktu"), _yerel(sunucu, "saglam", "/ok")
    for _ in range(3):
        "".join(router.akis("merhaba", [], sistem="s"))
    assert Sahte.gelen.count("/coktu") == 1 and Sahte.gelen.count("/ok") == 3
    assert router.SOGUMA_NEDEN[a["id"]] == "gecici" and b["id"] not in router.SOGUMA


def test_herkes_gecici_soguksa_son_care_yine_dener(sunucu):
    a = _yerel(sunucu, "tek", "/ok")
    router.SOGUMA[a["id"]] = time.time() + 15
    router.SOGUMA_NEDEN[a["id"]] = "gecici"                                # örneğin internet kısa süre kopmuştu
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
    assert a["id"] not in router.SOGUMA                                    # başarılı olunca soğutma silinir


def test_limit_soğutması_son_care_kapsamina_girmez(sunucu):
    a = _yerel(sunucu, "tek", "/ok")
    router.SOGUMA[a["id"]] = time.time() + 300
    router.SOGUMA_NEDEN[a["id"]] = "limit"
    with pytest.raises(router.RouterHatasi):
        "".join(router.akis("merhaba", [], sistem="s"))
    assert Sahte.gelen == []                                               # kota dolu API'ye boşuna gidilmedi


def test_bozuk_combo_dosyasi_router_i_durdurmaz(sunucu):
    _yerel(sunucu, "tek", "/ok")
    combo.DOSYA.parent.mkdir(exist_ok=True)
    combo.DOSYA.write_text('{"combolar": "bozuk", "rotalar": 5}', encoding="utf-8")
    assert "".join(router.akis("merhaba", [], sistem="s")) == "Tamam efendim."
