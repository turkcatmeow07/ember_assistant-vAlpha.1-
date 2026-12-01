# -*- coding: utf-8 -*-
"""Hata cümlesi ve teknik özet: ham sağlayıcı metni ekrana sızmamalı, 429 gerçek nedeniyle söylenmeli."""
import ember

HAM_429 = ('HTTP 429 {"error":{"message":"Rate limit reached for model `openai/gpt-oss-20b` in organization '
           '`org_01abc` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Used 6959, '
           'Requested 4002. Please try again in 22.2075s."}}')


def test_teknik_ozet_429_sizdirmaz():
    ozet = ember.teknik_ozet(HAM_429, 429)
    assert "org_" not in ozet and "{" not in ozet
    assert "limit doldu" in ozet and "22" in ozet


def test_teknik_ozet_diger_kodlar():
    assert "anahtar" in ember.teknik_ozet("HTTP 401 invalid", 401)
    assert "bulunamadı" in ember.teknik_ozet("HTTP 404", 404)
    assert "sağlayıcı tarafında" in ember.teknik_ozet("HTTP 503", 503)
    assert "org_***" in ember.teknik_ozet("bilinmeyen org_01xyz hatası", 0)


def test_hata_bekleme():
    assert abs(ember.hata_bekleme(HAM_429) - 22.2075) < 0.001
    assert ember.hata_bekleme("alakasız") is None


def test_limit_cumlesi_baglanti_demez_ve_sayi_yazili():
    c = ember.hata_cumlesi_sec(429, 22.2)
    assert "ulaşamıyorum" not in c and "Beynime" not in c
    assert "yirmi iki" in c and not any(ch.isdigit() for ch in c)


def test_anahtar_cumlesi():
    assert "anahtar" in ember.hata_cumlesi_sec(401).lower()


def test_genel_cumle_yine_calisir():
    assert ember.hata_cumlesi_sec() in ember.HATA_CUMLELERI
    assert ember.hata_cumlesi_sec(0) in ember.HATA_CUMLELERI


def test_kod_bul():
    assert ember._kod_bul(["Groq küçük: HTTP 429 {...}"]) == 429
    assert ember._kod_bul(["x: bağlantı hatası"]) == 0
