# -*- coding: utf-8 -*-
"""Uyandırıcı karar mantığı testleri:  python -m pytest test_uyan_akis.py"""
from uyan_akis import KOMUT_BEKLE, Eylem, UyanAkisi


class Saat:
    t = 1000.0

    def __call__(self):
        return self.t


def yeni():
    s = Saat()
    return UyanAkisi(s), s


def test_yarim_metinde_ad_bir_kez_uyandirir():
    a, _ = yeni()
    assert a.kismi("em") == []
    assert a.kismi("ember") == [Eylem("", "ad")]
    assert a.kismi("ember saat") == []          # aynı söylemde ikinci sinyal yok


def test_komut_tam_metinden_gider():
    a, _ = yeni()
    a.kismi("hey ember")
    assert a.son("hey ember saat kaç") == [Eylem("saat kaç", "ad")]


def test_yalniz_ad_sonra_komut():
    a, s = yeni()
    assert a.son("ember") == [Eylem("", "ad")]
    s.t += 3
    assert a.son("yarın hava nasıl olacak") == [Eylem("yarın hava nasıl olacak", "ad")]
    s.t += 1
    assert a.son("yarın hava nasıl olacak") == []   # komut penceresi bir kez kullanılır


def test_komut_penceresi_dolunca_sıradan_laf_komut_sayilmaz():
    a, s = yeni()
    a.son("ember")
    s.t += KOMUT_BEKLE + 1
    assert a.son("bugün çok yoruldum") == []


def test_ad_olmadan_gelen_laf_komut_degil():
    a, _ = yeni()
    assert a.son("bugün hava güzel") == []


def test_yarim_ad_yanlis_pozitifse_tam_metin_sessiz():
    a, _ = yeni()
    a.kismi("ambar")                             # yarım metinde uyandırıldı
    assert a.son("ambarda ne var") == []         # tam metinde ad yok: ek sinyal yok
    assert a.kismi("amber") == [Eylem("", "ad")]  # sonraki söylemde yeniden çalışır


def test_dur_yarim_metinde_hemen_kesilir():
    a, _ = yeni()
    assert a.kismi("ember") == [Eylem("", "ad")]
    assert a.kismi("ember dur") == [Eylem("", "dur")]
    assert a.kismi("ember dur") == []
    assert a.son("ember dur") == []              # ikinci kez kesme sinyali yok


def test_dur_yalniz_tam_metinde_gelirse_de_gider():
    a, _ = yeni()
    assert a.son("hey amber sus") == [Eylem("", "dur")]


def test_ember_durumu_ozetle_dur_degil():
    a, _ = yeni()
    assert a.son("ember durumu özetle") == [Eylem("durumu özetle", "ad")]


def test_ad_sonrasi_tek_dur_sozu_keser():
    a, s = yeni()
    a.son("ember")
    s.t += 2
    assert a.son("dur") == [Eylem("", "dur")]


def test_gurultu_tek_harf_komut_sayilmaz():
    a, s = yeni()
    a.son("ember")
    s.t += 1
    assert a.son("e") == []


def test_kisayol_sonrasi_ilk_soz_komut_olur():
    a, s = yeni()
    a.komut_bekle_ac()
    s.t += 2
    assert a.son("yarın hava nasıl") == [Eylem("yarın hava nasıl", "ad")]


def test_kisayol_penceresi_dolunca_komut_sayilmaz():
    a, s = yeni()
    a.komut_bekle_ac()
    s.t += KOMUT_BEKLE + 1
    assert a.son("yarın hava nasıl") == []


def test_ambarda_yanlis_pozitif_yok():
    a, _ = yeni()
    assert a.kismi("ambarda") == []
    assert a.son("ambarda ne var") == []


def test_mikrofonu_kapat_komutu_yerel_eylem_olur():
    a, _ = yeni()
    assert a.son("Ember mikrofonu kapat") == [Eylem("", "mikrofon_kapat")]


def test_yalniz_ember_sonra_mikrofonu_kapat():
    a, saat = yeni()
    assert a.son("Ember") == [Eylem("", "ad")]
    saat.t += 2
    assert a.son("mikrofonu kapat") == [Eylem("", "mikrofon_kapat")]


def test_mikrofon_ac_komutu_uyandirici_acikken_taninir():
    a, _ = yeni()
    assert a.son("Hey Ember mikrofonu aç") == [Eylem("", "mikrofon_ac")]


def test_mikrofon_sozu_olmayan_kapat_komutu_normal_kalir():
    a, _ = yeni()
    assert a.son("Ember bilgisayarı kapat") == [Eylem("bilgisayarı kapat", "ad")]
