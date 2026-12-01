"""Ortak kişisel hafıza (notlar): konum güvenliği, komutlar, silme, arama ve sohbet akışı."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import kisisel_hafiza as kh  # noqa: E402


@pytest.fixture
def hafiza(tmp_path, monkeypatch):
    d = tmp_path / "EMBER_Hafiza"
    monkeypatch.setenv("EMBER_HAFIZA_DIZINI", str(d))
    return d


def test_hafiza_proje_klasorunun_icinde_olamaz(monkeypatch):
    monkeypatch.setenv("EMBER_HAFIZA_DIZINI", str(ROOT / "app" / "data" / "hafiza"))
    with pytest.raises(kh.HafizaHatasi):
        kh.hafiza_dizini()
    assert "proje klasörünün içinde" in kh.komut_isle("not al: deneme")


def test_varsayilan_konum_kullanici_klasorunde(monkeypatch, tmp_path):
    monkeypatch.delenv("EMBER_HAFIZA_DIZINI", raising=False)
    monkeypatch.setattr(kh.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(kh, "APP", tmp_path / "yok")      # konum dosyası bulunmasın
    assert kh.hafiza_dizini() == (tmp_path / "EMBER_Hafiza").resolve()


def test_not_al_listele_ara_sil(hafiza):
    assert kh.komut_isle("not al: Yarın saat 9'da DGS kitabını al", "telefon").startswith("Not alındı")
    kh.komut_isle("Şunu not al, İskenderun'a otobüs 18.30")
    kh.komut_isle("notla Japonca kanji tekrarı")
    liste = kh.komut_isle("notlarım")
    assert liste.count("\n") == 3 and "DGS" in liste and "otobüs" in liste
    ara = kh.komut_isle("not ara: japonca")
    assert "kanji" in ara and "DGS" not in ara
    assert "bulunamadı" in kh.komut_isle("notlarda ara uçak")
    assert kh.komut_isle("son notu sil").startswith("Son not silindi: Japonca")
    assert "kanji" not in kh.komut_isle("notlarım")
    kayitlar = [json.loads(s) for s in (hafiza / "notlar.jsonl").read_text(encoding="utf-8").splitlines()]
    assert kayitlar[0]["kaynak"] == "telefon"
    assert any(k.get("sil") for k in kayitlar)          # silme eklemeli: eski satır dosyada durur
    assert any("kanji" in k.get("metin", "") for k in kayitlar)


def test_id_ile_silme(hafiza):
    kimlik = kh.not_ekle("geçici not")["id"]
    assert kh.komut_isle(f"not sil {kimlik}") == "Not silindi."
    assert kh.komut_isle(f"not sil {kimlik}") == "Bu numarada not bulamadım."


def test_not_dogrultme_yeni_surumu_yazar_ve_eski_notu_gizler(hafiza):
    eski = kh.not_ekle("DGS denemesi cumartesi")
    cevap = kh.komut_isle(f"not düzelt {eski['id']}: DGS denemesi pazar")
    assert cevap.startswith("Not düzeltildi. Yeni numarası: ")
    assert "cumartesi" not in kh.komut_isle("notlarım")
    assert "pazar" in kh.komut_isle("notlarım")
    assert not any(row["id"] == eski["id"] for row in kh.graf_ara("DGS"))


def test_turkce_buyuk_kucuk_harf_aramasi(hafiza):
    kh.not_ekle("IŞIK faturası ödenecek")
    kh.not_ekle("İzmir uçağı")
    assert kh.not_ara("ışık")
    assert kh.not_ara("izmir")


def test_normal_cumleler_komut_sayilmaz(hafiza):
    for m in ["not almak güzel bir alışkanlık", "bugün hava nasıl", "hatırla bakalım dün ne yaptık",
              "notlarım kötü geldi sınavda ne yapmalıyım", "yarın notlar açıklanıyor"]:
        assert kh.komut_isle(m) is None, m
    assert not (hafiza / "notlar.jsonl").exists()


def test_bozuk_satir_dosyayi_bozmaz(hafiza):
    kh.not_ekle("sağlam not")
    with open(hafiza / "notlar.jsonl", "a", encoding="utf-8") as f:
        f.write("{bozuk json\n[1,2]\n")
    assert [n["metin"] for n in kh.son_notlar()] == ["sağlam not"]
    kh.not_ekle("ikinci")
    assert len(kh.son_notlar()) == 2


def test_uzun_not_kirpilir_ve_bos_not_eklenmez(hafiza):
    assert len(kh.not_ekle("x" * 5000)["metin"]) == kh.MAX_NOT
    with pytest.raises(kh.HafizaHatasi):
        kh.not_ekle("   ")


def test_hafiza_konumu_komutu(hafiza):
    assert str(hafiza.resolve()) in kh.komut_isle("hafıza nerede")


def test_yetenek_kaydi_gercek_konumu_raporlar(hafiza):
    from cekirdek.yetenek_kaydi import YetenekKaydi
    kayit = YetenekKaydi(ROOT / "app")
    durum, aciklama = kayit._check("personal_notes", tools_for_turn=False)
    assert durum == "available" and str(hafiza.resolve()) in aciklama
