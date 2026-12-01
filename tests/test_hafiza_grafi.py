# -*- coding: utf-8 -*-
"""Kişisel hafızanın kavram grafiği ve salt-okunur model aracı."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import araclar.hafiza as hafiza_araci  # noqa: E402
import kisisel_hafiza  # noqa: E402
from araclar import dongu, kayit  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_memory(tmp_path, monkeypatch):
    monkeypatch.setenv("EMBER_HAFIZA_DIZINI", str(tmp_path / "EMBER_Hafiza"))
    kayit.ARACLAR.clear()


def test_graph_search_finds_direct_and_concept_related_notes():
    kisisel_hafiza.not_ekle("DGS 2027 hedefim ODTÜ EEM.")
    kisisel_hafiza.not_ekle("ODTÜ kampüsü Ankara'da; EEM için haftalık deneme yapıyorum.")
    rows = kisisel_hafiza.graf_ara("DGS 2027", adet=5)
    assert len(rows) == 2
    assert rows[0]["eslesme"] == "doğrudan"
    assert rows[1]["eslesme"] == "ilişkili"
    assert "ODTÜ" in rows[1]["metin"]


@pytest.mark.parametrize("text", [
    "API anahtarı: sk-example-secret",
    "e-posta şifresi: abc123",
    "IBAN: TR330006100519786457841326",
    "T.C. kimlik numarası: 12345678901",
    "Adres e-posta: ember@example.com",
    "Telefonum 0555 123 45 67",
])
def test_sensitive_credentials_and_identifiers_are_rejected(text):
    with pytest.raises(kisisel_hafiza.HafizaHatasi, match="hafızaya yazılamaz"):
        kisisel_hafiza.not_ekle(text)


def test_memory_tool_is_read_only_and_only_exposed_on_recall_triggers():
    kisisel_hafiza.not_ekle("Pazar günleri DGS denemesi yapıyorum.")
    hafiza_araci.kaydet()
    tool = kayit.ARACLAR["bellek_ara"]
    assert tool.risk == kayit.OKUMA
    assert dongu.tetik_eslesti("Geçen sefer ne konuşmuştuk?", tool.tetik)
    assert not dongu.tetik_eslesti("Bugün hava nasıl?", tool.tetik)
    result = kayit.calistir("bellek_ara", {"sorgu": "DGS pazar"})
    assert "Pazar günleri DGS denemesi" in result
    assert "<<DIŞ_VERİ kaynak=hafiza>>" in result
    assert "sil" not in tool.parametreler["properties"]
