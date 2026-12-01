# -*- coding: utf-8 -*-
"""Ad tanıma testleri:  python -m pytest test_ad_bul.py"""
import pytest

from ad_bul import adi_bul


@pytest.mark.parametrize("metin", [
    "ember", "Ember", "EMBER", "hey ember", "Hey Amber", "amber", "ambar", "hey ambar", "emper", "embır",
    "em ber", "am ber", "enber", "ımber", "ember'e", "ember'in", "tamam ember", "merhaba ember",
])
def test_ad_taninir(metin):
    assert adi_bul(metin).bulundu


@pytest.mark.parametrize("metin", [
    "bugün hava güzel", "saat kaç", "ambarda ne var", "ambarlı ne tarafta", "ambarı kim açtı",
    "dün ember ile konuştum", "yarın toplantı var ember", "ambar kapısı bozuk", "", "   ",
    "emir verdim", "ben eve gidiyorum",
])
def test_yanlis_pozitif_yok(metin):
    assert not adi_bul(metin).bulundu


def test_komut_ayrilir():
    s = adi_bul("Ember saat kaç")
    assert (s.bulundu, s.komut, s.tur) == (True, "saat kaç", "ad")
    s = adi_bul("Hey Amber, yarın hava nasıl")
    assert (s.komut, s.tur) == ("yarın hava nasıl", "ad")


@pytest.mark.parametrize("metin", ["ember dur", "ember sus", "ember yeter", "ember kes", "hey amber sus", "ember ember dur"])
def test_dur_sozleri(metin):
    s = adi_bul(metin)
    assert s.bulundu and s.tur == "dur" and s.komut in ("dur", "sus", "yeter", "kes")


def test_dur_ile_baslayan_komut_dur_degil():
    assert adi_bul("ember durumu özetle").tur == "ad"


def test_yalniz_ad_komutsuz():
    s = adi_bul("ember")
    assert s.bulundu and s.komut == "" and s.tur == "ad"
