# -*- coding: utf-8 -*-
"""app/hakem.py: iş boyutu kararı, değişmez kurallar ve gizlilik."""
import pytest

import hakem

LISTE_ISI = (
    "Şu üç işi yap:\n"
    "1. Ücretsiz LLM API'lerini araştır ve karşılaştır\n"
    "2. Her birinin günlük kotasını bul\n"
    "3. Sonuçları kısa bir rapor olarak yaz\n"
)

UZUN_ISI = LISTE_ISI + (
    "Önce kaynakları incele, sonra mimariyi tasarla, ardından kodu yaz, en son test et. "
    "Ayrıca bir de sunum hazırla. " + "Ayrıntı. " * 60
)


def test_selam_dogrudan_cevaplanir():
    k = hakem.degerlendir("Merhaba, nasılsın?")
    assert k.seviye == "dogrudan"
    assert k.isciler == () and k.paralellik == 0 and not k.elestirmen
    assert k.tahmini_cagri == 1


def test_tek_odakli_orta_is_uzman_olur():
    k = hakem.degerlendir("Python ile bir dosya okuyan kod yaz. " + "Kısa açıklama ekle. " * 12)
    assert k.seviye in ("dogrudan", "uzman")


def test_liste_halindeki_arastirma_isi_paralel_olur():
    k = hakem.degerlendir(LISTE_ISI, saglayici_yuvasi=2, kota_butcesi=5)
    assert k.seviye in ("paralel", "orkestra")
    assert k.paralellik == 2
    assert len(k.isciler) == 2
    assert "arastirmaci" in k.isciler


def test_buyuk_cok_adimli_is_orkestra_olur_ve_elestirmen_ister():
    k = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=2, kota_butcesi=5, en_cok_paralel=3)
    assert k.seviye == "orkestra"
    assert k.elestirmen is True
    assert 2 <= k.paralellik <= hakem.MAX_PARALEL
    assert k.tahmini_cagri == k.paralellik + 3


def test_duygusal_konusma_asla_bolunmez():
    k = hakem.degerlendir(UZUN_ISI, sinif="duygusal")
    assert k.seviye == "dogrudan"
    assert any(g.startswith("duygusal_bolunmez") for g in k.gerekceler)


def test_etkin_agent_yoksa_dogrudan():
    k = hakem.degerlendir(UZUN_ISI, etkin_agent_sayisi=0)
    assert k.seviye == "dogrudan"


def test_hassas_veri_en_cok_uzman_olur():
    k = hakem.degerlendir(UZUN_ISI + "\nKartım 4111111111111111 ve IBAN TR12 3456 7890 1234 5678 9012 34")
    assert k.seviye in ("uzman", "dogrudan")
    assert "hassas" in k.sinyaller
    assert k.paralellik <= 1


@pytest.mark.parametrize("metin", [
    "Kartım 4111111111111111",
    "IBAN TR12 3456 7890 1234 5678 9012 34",
    "API anahtarım sk-abcdefghijklmnopqrstuvwxyz123456",
    "Parolam: gizli",
])
def test_hassas_veri_sinyali_belirler_ve_metni_dondurmez(metin):
    assert hakem.hassas_veri_var(metin) is True


def test_hassas_veri_sinyali_metinsiz_girdiyi_reddeder():
    with pytest.raises(ValueError):
        hakem.hassas_veri_var(None)


def test_kaynak_baskisi_yuksekse_paralellik_kapanir():
    k = hakem.degerlendir(UZUN_ISI, kaynak_baskisi="yuksek", saglayici_yuvasi=2, kota_butcesi=5)
    assert k.seviye == "uzman"
    assert k.paralellik == 1


def test_bos_saglayici_yuvasi_azsa_paralel_yapilmaz():
    k = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=1, kota_butcesi=5)
    assert k.seviye == "uzman"
    assert any(g.startswith("yetersiz_yuva") for g in k.gerekceler)


def test_paralellik_yuva_ve_sinira_gore_kisilir():
    k = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=2, kota_butcesi=5, en_cok_paralel=3)
    assert k.paralellik == 2
    k = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=9, kota_butcesi=50, en_cok_paralel=99)
    assert k.paralellik <= hakem.MAX_PARALEL


def test_kota_butcesi_seviyeyi_kademeli_dusurur():
    tam = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=2, kota_butcesi=10, en_cok_paralel=3)
    assert tam.seviye == "orkestra"
    dar = hakem.degerlendir(UZUN_ISI, en_cok_paralel=3, kota_butcesi=4)
    assert dar.tahmini_cagri <= 4
    assert hakem.SEVIYELER.index(dar.seviye) < hakem.SEVIYELER.index("orkestra")
    sifir = hakem.degerlendir(UZUN_ISI, kota_butcesi=0)
    assert sifir.seviye == "dogrudan" and sifir.isciler == ()


def test_kota_butcesi_yeterliyse_seviye_degismez():
    tam = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=2, kota_butcesi=10, en_cok_paralel=3)
    bol = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=2, en_cok_paralel=3, kota_butcesi=50)
    assert bol.seviye == tam.seviye and bol.tahmini_cagri == tam.tahmini_cagri


def test_kota_bilinmiyorsa_devir_ve_paralellik_fail_closed():
    k = hakem.degerlendir(UZUN_ISI, saglayici_yuvasi=9)
    assert k.seviye == "dogrudan" and k.paralellik == 0
    assert "kota_bilinmiyor:orkestra->dogrudan" in k.gerekceler


@pytest.mark.parametrize("mod,beklenen", [
    ("ucretsiz", "free_only"), ("dengeli", "free_first"), ("ucretli", "inherit"),
])
def test_mod_model_politikasina_eslenir(mod, beklenen):
    assert hakem.degerlendir("selam", mod=mod).model_politikasi == beklenen


def test_varsayilan_mod_ucretsizdir():
    assert hakem.degerlendir(UZUN_ISI).model_politikasi == "free_only"


def test_karar_deterministiktir():
    assert hakem.degerlendir(UZUN_ISI) == hakem.degerlendir(UZUN_ISI)


def test_karar_kullanici_metnini_icermez():
    gizli = "gizli-proje-adi-xyz"
    k = hakem.degerlendir(LISTE_ISI + gizli)
    assert gizli not in repr(k.sozluk())
    assert gizli not in repr(k)


def test_turkce_buyuk_harf_sinyali_kacirmaz():
    kucuk = hakem.degerlendir("karşılaştır ve incele " + "ayrıntı " * 30)
    buyuk = hakem.degerlendir("KARŞILAŞTIR VE İNCELE " + "AYRINTI " * 30)
    assert "arastirma" in kucuk.sinyaller and "arastirma" in buyuk.sinyaller


@pytest.mark.parametrize("kwargs", [
    {"mod": "bedava"}, {"kaynak_baskisi": "orta"}, {"sinif": "bilinmiyor"},
])
def test_gecersiz_arguman_reddedilir(kwargs):
    with pytest.raises(ValueError):
        hakem.degerlendir("selam", **kwargs)


def test_mesaj_metin_olmali():
    with pytest.raises(ValueError):
        hakem.degerlendir(None)


def test_tahmini_cagri_seviyelere_gore_artar():
    assert hakem.tahmini_cagri("dogrudan") == 1
    assert hakem.tahmini_cagri("uzman") == 1
    assert hakem.tahmini_cagri("paralel", 2) == 3
    assert hakem.tahmini_cagri("orkestra", 3) == 6
    with pytest.raises(ValueError):
        hakem.tahmini_cagri("yok")
