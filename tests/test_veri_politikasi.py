# -*- coding: utf-8 -*-
"""app/veri_politikasi.py: kişisel veri modları (blocked / needs_approval / always_allow) ve fail-closed kurallar."""
from pathlib import Path

import pytest

import veri_politikasi as vp

GIZLI = {"id": "g", "veri_sinifi": "dogrulanmis_gizli"}
EGITIM = {"id": "e", "veri_sinifi": "egitimde_kullanilabilir"}
BILINMEYEN = {"id": "b"}


def _k(saglayici, **kw):
    kw.setdefault("kisisel", True)
    return vp.karar_ver(saglayici, **kw)


@pytest.mark.parametrize("saglayici", [GIZLI, EGITIM, BILINMEYEN])
@pytest.mark.parametrize("mod", vp.MODLAR)
def test_kisisel_veri_yoksa_sinif_ve_mod_onemsizdir(saglayici, mod):
    k = _k(saglayici, kisisel=False, varsayilan_mod=mod)
    assert k.sonuc == vp.IZINLI and k.neden == "kisisel_degil"


@pytest.mark.parametrize("mod", vp.MODLAR)
def test_dogrulanmis_gizli_saglayiciya_kisisel_gorev_gider(mod):
    assert _k(GIZLI, varsayilan_mod=mod).sonuc == vp.IZINLI


@pytest.mark.parametrize("saglayici", [EGITIM, BILINMEYEN])
def test_dogrulanmamis_saglayicida_uc_mod(saglayici):
    assert _k(saglayici, varsayilan_mod="blocked").sonuc == vp.ENGELLI
    assert _k(saglayici, varsayilan_mod="needs_approval").sonuc == vp.ONAY_GEREKLI
    assert _k(saglayici, varsayilan_mod="always_allow").sonuc == vp.IZINLI


def test_varsayilan_mod_blocked_ve_etiketsiz_saglayici_bilinmiyor():
    assert vp.VARSAYILAN_MOD == "blocked"
    k = _k(BILINMEYEN)
    assert k.sonuc == vp.ENGELLI and k.sinif == "bilinmiyor" and k.mod == "blocked"


def test_yerel_adres_sinifi_yukseltmez():
    yerel = {"id": "y", "adres": "http://localhost:20128/v1/chat/completions", "yerel": True}
    assert vp.sinif_oku(yerel) == "bilinmiyor"
    assert _k(yerel).sonuc == vp.ENGELLI


@pytest.mark.parametrize("bozuk", [None, "", "gizli", 7, ["dogrulanmis_gizli"], "DOGRULANMIS_GIZLI"])
def test_gecersiz_sinif_bilinmiyor_sayilir(bozuk):
    assert vp.sinif_oku({"veri_sinifi": bozuk}) == "bilinmiyor"
    assert _k({"veri_sinifi": bozuk}).sonuc == vp.ENGELLI


@pytest.mark.parametrize("bozuk", [None, "", 0, [], "tamam"])
def test_saglayici_sozluk_degilse_bilinmiyor(bozuk):
    assert vp.sinif_oku(bozuk) == "bilinmiyor"
    assert _k(bozuk).sonuc == vp.ENGELLI


def test_gecersiz_genel_mod_blocked_olur():
    for bozuk in ("allow", "", None, 3):
        assert _k(BILINMEYEN, varsayilan_mod=bozuk).sonuc == vp.ENGELLI


def test_saglayici_ozel_modu_genel_modu_ezer_iki_yonde():
    gevsek = dict(BILINMEYEN, kisisel_veri_modu="always_allow")
    siki = dict(BILINMEYEN, kisisel_veri_modu="blocked")
    assert _k(gevsek, varsayilan_mod="blocked").sonuc == vp.IZINLI
    assert _k(siki, varsayilan_mod="always_allow").sonuc == vp.ENGELLI
    assert _k(dict(BILINMEYEN, kisisel_veri_modu="needs_approval")).sonuc == vp.ONAY_GEREKLI


def test_gecersiz_saglayici_modu_genel_always_allow_olsa_bile_blocked_olur():
    for bozuk in ("allow", "", 5, ["always_allow"]):
        s = dict(BILINMEYEN, kisisel_veri_modu=bozuk)
        k = _k(s, varsayilan_mod="always_allow")
        assert k.sonuc == vp.ENGELLI and k.mod == "blocked"


def test_modu_olmayan_saglayici_genel_modu_kullanir():
    s = dict(BILINMEYEN, kisisel_veri_modu=None)
    assert _k(s, varsayilan_mod="needs_approval").sonuc == vp.ONAY_GEREKLI


def test_hassas_veri_dogrulanmamisa_sessizce_gitmez():
    assert _k(BILINMEYEN, hassas=True, varsayilan_mod="always_allow").sonuc == vp.ONAY_GEREKLI
    assert _k(BILINMEYEN, hassas=True, varsayilan_mod="needs_approval").sonuc == vp.ONAY_GEREKLI
    assert _k(BILINMEYEN, hassas=True, varsayilan_mod="blocked").sonuc == vp.ENGELLI
    assert _k(EGITIM, hassas=True, varsayilan_mod="always_allow").sonuc == vp.ONAY_GEREKLI


def test_hassas_veri_dogrulanmis_saglayiciya_gider():
    assert _k(GIZLI, hassas=True, varsayilan_mod="blocked").sonuc == vp.IZINLI


def test_hassas_tek_basina_kisisel_bayragi_olmadan_da_degerlendirilir():
    assert _k(BILINMEYEN, kisisel=False, hassas=True, varsayilan_mod="blocked").sonuc == vp.ENGELLI
    assert _k(BILINMEYEN, kisisel=False, hassas=True, varsayilan_mod="always_allow").sonuc == vp.ONAY_GEREKLI


@pytest.mark.parametrize("kw", [{"kisisel": None}, {"kisisel": 1}, {"kisisel": "evet"},
                                {"hassas": None}, {"hassas": 0}])
def test_bool_olmayan_bayrak_reddedilir(kw):
    kw.setdefault("kisisel", True)
    with pytest.raises(ValueError):
        vp.karar_ver(BILINMEYEN, **kw)
    with pytest.raises(ValueError):
        vp.rotayi_ayir(["b"], {"b": BILINMEYEN}, **kw)


def test_gonderilebilir_onay_ancak_acik_onayla_gecer():
    izin = _k(GIZLI)
    onay = _k(BILINMEYEN, varsayilan_mod="needs_approval")
    yasak = _k(BILINMEYEN)
    assert vp.gonderilebilir(izin) is True
    assert vp.gonderilebilir(onay) is False
    assert vp.gonderilebilir(onay, onaylandi=True) is True
    assert vp.gonderilebilir(onay, onaylandi="evet") is False      # yalnız gerçek True onay sayılır
    assert vp.gonderilebilir(yasak, onaylandi=True) is False        # engelli onayla açılmaz
    assert vp.gonderilebilir(None, onaylandi=True) is False
    assert vp.gonderilebilir({"sonuc": "izinli"}) is False          # sahte karar nesnesi kabul edilmez


def test_rotayi_ayir_siralari_korur_ve_bilinmeyeni_engeller():
    sag = {"a": GIZLI, "b": BILINMEYEN, "c": dict(EGITIM, kisisel_veri_modu="needs_approval"),
           "d": dict(BILINMEYEN, kisisel_veri_modu="always_allow"), "e": GIZLI}
    r = vp.rotayi_ayir(["d", "b", "a", "yok", "c", "e"], sag, kisisel=True)
    assert r.izinli == ("d", "a", "e")
    assert r.onay_gerekli == ("c",)
    assert r.engelli == ("b", "yok")


def test_rotayi_ayir_kisisel_degilse_hepsi_izinli():
    sag = {"a": GIZLI, "b": BILINMEYEN}
    r = vp.rotayi_ayir(["a", "b"], sag, kisisel=False)
    assert r.izinli == ("a", "b") and not r.onay_gerekli and not r.engelli


def test_rotayi_ayir_bozuk_girdide_kapali_kalir():
    assert vp.rotayi_ayir(["a"], None, kisisel=True).engelli == ("a",)
    assert vp.rotayi_ayir(None, {}, kisisel=True) == vp.RotaAyrimi((), (), ())


def test_karar_deterministik_ve_degistirilemez():
    assert _k(EGITIM) == _k(EGITIM)
    with pytest.raises(Exception):
        _k(EGITIM).sonuc = "izinli"


def test_karar_ve_ayrim_metin_veya_sir_icermez():
    s = {"id": "x", "adres": "https://gizli-host.example/v1", "anahtar": "sk-gizli-anahtar-123456789",
         "ad": "OzelAd", "veri_sinifi": "egitimde_kullanilabilir"}
    k = _k(s, varsayilan_mod="needs_approval")
    r = vp.rotayi_ayir(["x"], {"x": s}, kisisel=True, varsayilan_mod="needs_approval")
    for metin in (repr(k), repr(k.sozluk()), repr(r), repr(r.sozluk())):
        assert "sk-gizli" not in metin and "gizli-host" not in metin and "OzelAd" not in metin


def test_modul_apiler_router_hakem_icermez():
    kaynak = Path(vp.__file__).read_text(encoding="utf-8")
    for yasak in ("import apiler", "import router", "import hakem", "from apiler", "from router", "from hakem"):
        assert yasak not in kaynak
