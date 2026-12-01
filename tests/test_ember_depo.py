"""SQLite görev ve hatırlatıcı deposu testleri."""
from datetime import datetime, timedelta, timezone
import json
import sqlite3

import pytest

from ember_depo import EmberDepo, DepoHatasi


@pytest.fixture

def depo(tmp_path):
    return EmberDepo(tmp_path / "ember_test.db")


def test_gorev_olusturma_ve_listeleme(depo):
    g = depo.gorev_ekle("Mikrofonu doğrula", oncelik=1, son_tarih="2026-12-01", proje="EMBER", etiketler=["ses"])
    assert g["baslik"] == "Mikrofonu doğrula"
    assert g["durum"] == "acik"
    assert g["etiketler"] == ["ses"]
    assert depo.gorev_getir(g["id"])["proje"] == "EMBER"
    assert depo.gorevleri_listele(durum="acik", proje="EMBER")[0]["id"] == g["id"]


def test_alt_gorev_iliskisi_tek_seviyelidir_ve_ust_gorev_erkenden_tamamlanamaz(depo):
    parent = depo.gorev_ekle("Agent sistemi")
    child = depo.gorev_ekle("Devir akışını test et", parent_id=parent["id"])
    assert child["parent_id"] == parent["id"]
    assert depo.gorevleri_listele()[0]["parent_id"] == parent["id"]
    with pytest.raises(DepoHatasi, match="tüm alt görevler"):
        depo.gorev_durumunu_guncelle(parent["id"], "tamamlandi")
    with pytest.raises(DepoHatasi, match="kapatılamaz"):
        depo.gorev_arsivle(parent["id"])
    with pytest.raises(DepoHatasi, match="tek alt görev düzeyi"):
        depo.gorev_ekle("Üçüncü seviye", parent_id=child["id"])
    depo.gorev_durumunu_guncelle(child["id"], "tamamlandi")
    assert depo.gorev_durumunu_guncelle(parent["id"], "tamamlandi")["durum"] == "tamamlandi"
    with pytest.raises(DepoHatasi, match="alt işi yeniden açılamaz"):
        depo.gorev_durumunu_guncelle(child["id"], "acik")
    created = depo.islem_gecmisi("gorev", child["id"])[-1]
    assert json.loads(created["ayrinti_json"])["parent_id"] == parent["id"]


def test_alt_gorev_var_olmayan_ve_kapali_ust_gorevleri_reddeder(depo):
    with pytest.raises(DepoHatasi, match="bulunamadı"):
        depo.gorev_ekle("Yetim görev", parent_id=999)
    done = depo.gorev_ekle("Tamamlanan")
    depo.gorev_durumunu_guncelle(done["id"], "tamamlandi")
    with pytest.raises(DepoHatasi, match="Tamamlanmış veya arşivlenmiş"):
        depo.gorev_ekle("Geç gelen alt görev", parent_id=done["id"])


def test_eski_gorev_veritabani_parent_id_eklenerek_migrate_edilir(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TABLE gorevler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            baslik TEXT NOT NULL, aciklama TEXT NOT NULL DEFAULT '',
            durum TEXT NOT NULL DEFAULT 'acik', oncelik INTEGER NOT NULL DEFAULT 3,
            son_tarih TEXT, proje TEXT, etiketler_json TEXT NOT NULL DEFAULT '[]',
            olusturuldu TEXT NOT NULL, guncellendi TEXT NOT NULL, tamamlandi TEXT
        )""")
        db.execute("INSERT INTO gorevler(baslik,olusturuldu,guncellendi) VALUES('Eski görev','now','now')")
    migrated = EmberDepo(path)
    parent = migrated.gorev_getir(1)
    assert parent["parent_id"] is None
    child = migrated.gorev_ekle("Yeni alt görev", parent_id=1)
    assert child["parent_id"] == 1


def test_gorev_onceligi_ve_baslik_dogrulamasi(depo):
    with pytest.raises(DepoHatasi):
        depo.gorev_ekle(" ")
    with pytest.raises(DepoHatasi):
        depo.gorev_ekle("Geçersiz öncelik", oncelik=6)
    with pytest.raises(DepoHatasi):
        depo.gorev_ekle("Boole öncelik", oncelik=True)


def test_gorev_durumu_degistirme_ve_arsivleme(depo):
    g = depo.gorev_ekle("Test görevi")
    g = depo.gorev_durumunu_guncelle(g["id"], "tamamlandi")
    assert g["durum"] == "tamamlandi"
    assert g["tamamlandi"]
    g = depo.gorev_arsivle(g["id"])
    assert g["durum"] == "arsiv"


def test_gorev_durum_hatalarini_reddeder(depo):
    g = depo.gorev_ekle("Durum testi")
    with pytest.raises(DepoHatasi):
        depo.gorev_durumunu_guncelle(g["id"], "rastgele")
    with pytest.raises(DepoHatasi):
        depo.gorev_durumunu_guncelle(999, "tamamlandi")


def test_hatirlatici_saat_dilimi_olmayan_zamani_reddeder(depo):
    with pytest.raises(DepoHatasi):
        depo.hatirlatici_ekle("Toplantı", "2026-12-01T09:00:00")


def test_hatirlatici_zamani_utcye_donusturulur(depo):
    yerel = datetime(2026, 12, 1, 9, 0, tzinfo=timezone(timedelta(hours=3)))
    h = depo.hatirlatici_ekle("Toplantı", yerel)
    assert h["hatirlatma_utc"] == "2026-12-01T06:00:00Z"


def test_suresi_gelen_hatirlatici_listelenir_ve_gonderildi_isaretlenir(depo):
    g = depo.gorev_ekle("Toplantıya hazırlan")
    zaman = datetime.now(timezone.utc) - timedelta(minutes=1)
    h = depo.hatirlatici_ekle("Toplantı 5 dakika sonra", zaman, g["id"])
    gelen = depo.bekleyen_hatirlaticilar()
    assert any(x["id"] == h["id"] for x in gelen)
    gonderildi = depo.hatirlatici_durumunu_guncelle(h["id"], "gonderildi")
    assert gonderildi["durum"] == "gonderildi"
    assert gonderildi["gonderildi"]
    assert all(x["id"] != h["id"] for x in depo.bekleyen_hatirlaticilar())


def test_hatirlatici_erteleme_yeni_zamani_kaydeder(depo):
    h = depo.hatirlatici_ekle("Su iç", datetime.now(timezone.utc) - timedelta(minutes=1))
    yeni = datetime.now(timezone.utc) + timedelta(hours=1)
    h = depo.hatirlatici_ertele(h["id"], yeni)
    assert h["durum"] == "ertelendi"
    assert h["hatirlatma_utc"].startswith(yeni.strftime("%Y-%m-%dT%H"))
    assert all(x["id"] != h["id"] for x in depo.bekleyen_hatirlaticilar())


def test_hatirlatici_var_olmayan_goreve_baglanamaz(depo):
    with pytest.raises(DepoHatasi):
        depo.hatirlatici_ekle("Görev hatırlatması", datetime.now(timezone.utc), 999)


def test_islem_gecmisi_gorev_olaylarini_kaydeder(depo):
    g = depo.gorev_ekle("Geçmiş testi")
    depo.gorev_durumunu_guncelle(g["id"], "suruyor")
    olaylar = depo.islem_gecmisi("gorev", g["id"])
    assert [o["olay"] for o in olaylar] == ["gorev_durumu_degisti", "gorev_olusturuldu"]


def test_hatirlaticilar_durumla_listeleme_destekler(depo):
    h1 = depo.hatirlatici_ekle("Birinci", datetime.now(timezone.utc) - timedelta(minutes=1))
    h2 = depo.hatirlatici_ekle("İkinci", datetime.now(timezone.utc) + timedelta(hours=1))
    assert len(depo.hatirlaticilari_listele()) == 2
    assert len(depo.hatirlaticilari_listele("bekliyor")) == 2
    depo.hatirlatici_durumunu_guncelle(h1["id"], "iptal")
    assert [x["id"] for x in depo.hatirlaticilari_listele("iptal")] == [h1["id"]]
    assert all(x["id"] != h2["id"] for x in depo.hatirlaticilari_listele("iptal"))


def test_hatirlatici_erteleme_yeni_zaman_olmadan_durumla_yapilamaz(depo):
    h = depo.hatirlatici_ekle("Erteleme testi", datetime.now(timezone.utc))
    with pytest.raises(DepoHatasi):
        depo.hatirlatici_durumunu_guncelle(h["id"], "ertelendi")


def test_son_tarih_formatini_dogrular(depo):
    with pytest.raises(DepoHatasi):
        depo.gorev_ekle("Hatalı tarih", son_tarih="yarın")
