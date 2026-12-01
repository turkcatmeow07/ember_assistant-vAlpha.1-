"""Cognee hafıza pilotunun doğruluk değerlendirme yardımcılarını sınar."""
from hafiza_pilot.cognee_turkce_pilot import dogruluk_kontrolu, normalize, sonuc_metinleri


def test_turkce_normalizasyonu_noktalama_ve_buyuk_harfleri_duzeltir():
    assert normalize("ÇAĞRI ilişkileri, Kaynak Kodu!") == "çağri ilişkileri kaynak kodu"


def test_basit_string_sonuc_beklenen_bilgiyi_buluyor():
    dogru, eksikler = dogruluk_kontrolu(
        ["Graphify, kaynak kodu ve fonksiyon çağrı ilişkilerini haritalar."],
        (("kaynak kodu",), ("çağrı ilişkisi", "fonksiyon")),
    )
    assert dogru is True
    assert eksikler == []


def test_alakasiz_sonuc_sadece_sonuc_dondu_diye_basari_sayilmiyor():
    dogru, eksikler = dogruluk_kontrolu(
        ["Vosk çevrimdışı uyandırma için kullanılır."],
        (("ema lightning",),),
    )
    assert dogru is False
    assert eksikler == ["ema lightning"]


def test_cognee_dict_ve_nesne_sonuclari_metin_olarak_cikarilir():
    class Kayit:
        text = "Mikrofon kapalı, uyandırma bekleniyor veya komut dinleniyor."
        source = "ember_notlari"

    metinler = sonuc_metinleri({"result": [Kayit()]})
    birleşik = " ".join(metinler)
    dogru, _ = dogruluk_kontrolu(
        birleşik,
        (("kapalı",), ("uyandırma bekleniyor",), ("komut dinleniyor",)),
    )
    assert dogru is True
