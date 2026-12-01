# -*- coding: utf-8 -*-
"""Sağlayıcı başına sınırlı, süreç içi kota gözlemi."""
import kota_defteri
import pytest


@pytest.fixture(autouse=True)
def temizle():
    kota_defteri.sifirla_test_icin()
    yield
    kota_defteri.sifirla_test_icin()


def test_gercek_istekleri_429_ve_etkin_yuvalari_sayar():
    first = kota_defteri.istek_baslat("provider-1", "Örnek API")
    second = kota_defteri.istek_baslat("provider-1", "Örnek API")
    assert first and second
    active = kota_defteri.gorunum("provider-1")
    assert active["istek_dakika"] == 2 and active["istek_saat"] == 2
    assert active["429_saat"] == 0 and active["etkin"] == 2
    assert active["kalan"] is None and active["kota_kaynagi"] == "bilinmiyor"

    kota_defteri.istek_bitir(first, 429)
    kota_defteri.istek_bitir(second, 200)
    done = kota_defteri.gorunum("provider-1")
    assert done["429_saat"] == 1 and done["etkin"] == 0
    assert done["son_http"] == 200


def test_kayitlar_zaman_penceresine_gore_sayilir(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(kota_defteri.time, "monotonic", lambda: now[0])
    token = kota_defteri.istek_baslat("provider-2", "API")
    kota_defteri.istek_bitir(token, 429)
    now[0] += 61
    view = kota_defteri.gorunum("provider-2")
    assert view["istek_dakika"] == 0
    assert view["istek_saat"] == 1 and view["429_saat"] == 1


def test_ornek_siniri_asilinca_sayim_eksik_olarak_isaretlenir(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(kota_defteri.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(kota_defteri, "MAX_ISTEK_KAYDI", 1)
    first = kota_defteri.istek_baslat("provider-5", "API")
    kota_defteri.istek_bitir(first, 200)
    second = kota_defteri.istek_baslat("provider-5", "API")
    view = kota_defteri.gorunum("provider-5")
    assert view["istek_dakika"] == 1 and view["tam_sayim"] is False
    kota_defteri.istek_bitir(second, 200)


def test_ayni_istek_ikinci_kez_bitirilirse_sayac_bozulmaz():
    token = kota_defteri.istek_baslat("provider-3", "API")
    kota_defteri.istek_bitir(token, 200)
    kota_defteri.istek_bitir(token, 429)
    view = kota_defteri.gorunum("provider-3")
    assert view["etkin"] == 0 and view["429_saat"] == 0 and view["son_http"] == 200


def test_guvenli_olmayan_saglayici_etiketi_gorunume_ve_kayda_girmez():
    kota_defteri.istek_baslat("provider-4", "sk-abcdefghijklmnopqrstuvwxyz123456")
    assert "sk-abcdefghijklmnopqrstuvwxyz123456" not in repr(kota_defteri._SAGLAYICILAR)
