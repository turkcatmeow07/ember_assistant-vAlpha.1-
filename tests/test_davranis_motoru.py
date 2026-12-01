"""EMBER davranış motorunun tur modlarını ve persona entegrasyonunu sınar."""
import json
from pathlib import Path

import ember
from davranis import davranis_profili, istem_eki


def test_muhendislik_istegi_analiz_ve_uygulamayi_birlikte_secer():
    profil = davranis_profili("JARVIS yapısını planla ve Ember'a entegre etmeye başla")
    assert profil.mod == "muhendislik"
    assert profil.derinlik == "derin"
    assert profil.inisiyatif == "istek_kapsaminda_uygula_ve_dogrula"


def test_kriz_modu_mizahi_kapatir():
    profil = davranis_profili("Evde yangın çıktı, duman var ve nefes alamıyorum", "duygusal")
    assert profil.mod == "kriz"
    assert profil.kriz_onceligi is True
    assert profil.mizah_izinli is False


def test_hassas_mod_mizahi_kapatir():
    profil = davranis_profili("Çok yorgunum ve kafam karışık", "duygusal")
    assert profil.mod == "hassas"
    assert profil.mizah_izinli is False


def test_sorun_giderme_modu_uygulanabilir_dogrulama_ister():
    profil = davranis_profili("Python kodu hata veriyor, çalışmıyor")
    assert profil.mod == "sorun_giderme"
    assert profil.inisiyatif == "istek_kapsaminda_uygula_ve_dogrula"


def test_durum_raporu_modu_olcum_uydurmamayi_soyler():
    ek = istem_eki("Render yüzde kaç tamamlandı?", "sohbet")
    assert "AKTİF MOD: DURUM RAPORU" in ek
    assert "tahmin uydurma" in ek


def test_sistem_isteminde_mevcut_persona_korunur_ve_muhendislik_katmani_eklenir():
    metin = ember.sistem_metni("Projeyi analiz et ve yeni modülü entegre et", "sohbet")
    assert "Sen EMBER'sin" in metin
    assert "KATMAN 2 — MUHAKEME VE KARAR" in metin
    assert "AKTİF MOD: MÜHENDİSLİK" in metin
    assert "DURUM" in metin


def test_katalog_93_sahne_ve_tum_kanıt_baglantilari_tutarlı():
    kok = Path(__file__).resolve().parents[1]
    katalog = json.loads((kok / "references" / "jarvis" / "davranis_katalogu.json").read_text(encoding="utf-8"))
    assert katalog["scene_count"] == 93
    assert len(katalog["scenes"]) == 93
    assert katalog["film_counts"] == {"Iron Man (2008)": 37, "Iron Man 2 (2010)": 26, "Iron Man 3 (2013)": 30}
    ids = {s["id"] for s in katalog["scenes"]}
    assert all(e["evidence"] and set(e["evidence"]).issubset(ids) for e in katalog["behavior_requirements"])


def test_katalogdaki_notlu_sahnede_yalnizca_jarvis_ifadesi_alinir():
    kok = Path(__file__).resolve().parents[1]
    katalog = json.loads((kok / "references" / "jarvis" / "davranis_katalogu.json").read_text(encoding="utf-8"))
    sahne = next(s for s in katalog["scenes"] if s["id"] == "IM3-28")
    assert sahne["jarvis_utterance"] == "Ready sir?"
    assert "Rhodey" in sahne["transcription_note"]


def test_router_secili_davranis_modunu_llm_istemine_aktarir(monkeypatch):
    """Gerçek sağlayıcıya gitmeden router -> davranış motoru -> istem akışını sınar."""
    import router

    gorulen = {}

    def sahte_akis(mesaj, onceki, sistem=None, dur=None, sinif=None, max_token=None, arac=None):
        gorulen.update({"mesaj": mesaj, "sistem": sistem, "sinif": sinif, "arac": arac})
        yield "entegrasyon tamam"

    monkeypatch.setattr(router, "akis", sahte_akis)
    monkeypatch.setenv("EMBER_DENETIM", "0")

    parcalar = list(router.akis_denetimli(
        "Ember mimarisini analiz et ve davranış motorunu entegre et",
        [],
        arac=False,
    ))

    assert parcalar == ["entegrasyon tamam"]
    assert "AKTİF MOD: MÜHENDİSLİK" in gorulen["sistem"]
    assert router.SON["davranis_modu"] == "muhendislik"
    assert router.SON["davranis_derinligi"] == "derin"
    assert router.SON["mizah_izinli"] is True


def test_router_kriz_modunu_mizah_kapali_olarak_isaretler(monkeypatch):
    import router

    gorulen = {}

    def sahte_akis(mesaj, onceki, sistem=None, dur=None, sinif=None, max_token=None, arac=None):
        gorulen["sistem"] = sistem
        yield "Önce güvenli yere çıkın ve 112'yi arayın."

    monkeypatch.setattr(router, "akis", sahte_akis)
    monkeypatch.setenv("EMBER_DENETIM", "0")

    list(router.akis_denetimli("Evde yangın çıktı, duman var", [], arac=False))

    assert router.SON["davranis_modu"] == "kriz"
    assert router.SON["mizah_izinli"] is False
    assert "AKTİF MOD: KRİZ" in gorulen["sistem"]


def test_katalog_analizinde_93_sahne_ve_14_gereksinim_var():
    kok = Path(__file__).resolve().parents[1]
    katalog = json.loads((kok / "references" / "jarvis" / "davranis_katalogu.json").read_text(encoding="utf-8"))
    assert len(katalog["behavior_requirements"]) == 14
    assert all(r.get("evidence") for r in katalog["behavior_requirements"])


def test_risk_sinyali_sil_sozcugunde_kelime_sinirini_kullanir():
    assert davranis_profili("Şu dosyayı sil").risk_sinyali is True
    assert davranis_profili("Tasarım çok silik olmuş").risk_sinyali is False
