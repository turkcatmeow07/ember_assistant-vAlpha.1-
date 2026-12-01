"""JARVIS kaynak kayıtlarındaki konuşmacı atfı incelemesinin tutarlılığını denetler.

Kural: konuşmacısı J.A.R.V.I.S. olmayan ya da tartışmalı sahne, pozitif davranış kanıtı sayılmaz.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references" / "jarvis"
DISLANANLAR = {"jarvis_degil", "tartismali"}
GECERLI_DURUM = {"jarvis_degil", "kismen_jarvis", "tartismali", "kaynak_celiskisi", "eksik_kayit"}
GECERLI_DOGRULAMA = {"dogrulandi", "dogrulanamadi", "dosya_notu"}


def _yukle(ad):
    return json.loads((REF / ad).read_text(encoding="utf-8"))


def test_her_inceleme_gecerli_durum_ve_dogrulama_tasir():
    katalog = _yukle("davranis_katalogu.json")
    incelenen = [s for s in katalog["scenes"] if "attribution_review" in s]
    assert incelenen, "attribution_review alanı olan sahne yok"
    for s in incelenen:
        a = s["attribution_review"]
        assert a["durum"] in GECERLI_DURUM, s["id"]
        assert a["dogrulama"] in GECERLI_DOGRULAMA, s["id"]
        assert a["not"].strip(), s["id"]
        # 'doğrulandı' denmişse en az bir web kaynağı gösterilmeli
        if a["dogrulama"] == "dogrulandi":
            assert a["kaynaklar"], f"{s['id']}: doğrulandı ama kaynak yok"


def test_dislanan_sahneler_davranis_kanitinda_kullanilmaz():
    katalog = _yukle("davranis_katalogu.json")
    dislanan = {
        s["id"] for s in katalog["scenes"]
        if s.get("attribution_review", {}).get("durum") in DISLANANLAR
    }
    assert {"IM2-07", "IM2-25", "IM1-07", "IM2-26", "IM3-17"} <= dislanan
    for b in katalog["behavior_requirements"]:
        assert b["evidence"], f"{b['id']}: kullanılabilir kanıt kalmadı"
        assert not (set(b["evidence"]) & dislanan), b["id"]
    cikarilan = {e for b in katalog["behavior_requirements"] for e in b.get("excluded_evidence", [])}
    assert {"IM2-07", "IM2-25", "IM1-07", "IM3-17"} <= cikarilan


def test_ozet_sahne_incelemeleriyle_ayni():
    katalog = _yukle("davranis_katalogu.json")
    ozet = katalog["attribution_summary"]["by_status"]
    gercek = {}
    for s in katalog["scenes"]:
        a = s.get("attribution_review")
        if a:
            gercek.setdefault(a["durum"], []).append(s["id"])
    assert ozet == gercek


def test_katalog_sahne_sayisi_degismedi():
    katalog = _yukle("davranis_katalogu.json")
    assert katalog["scene_count"] == len(katalog["scenes"]) == 93


def test_kismen_jarvis_sahnede_tony_cumlesi_jarvis_ifadesine_girmez():
    katalog = _yukle("davranis_katalogu.json")
    sahne = next(s for s in katalog["scenes"] if s["id"] == "IM3-03")
    assert "siesta" not in sahne["jarvis_utterance"].lower()
    assert "Tony" in sahne["transcription_note"]


def test_gereksinim_kaynak_ornekleri_dislanan_sahneyi_kanit_gostermez():
    katalog = _yukle("davranis_katalogu.json")
    dislanan = {
        s["id"] for s in katalog["scenes"]
        if s.get("attribution_review", {}).get("durum") in DISLANANLAR | {"kismen_jarvis"}
    }
    for r in _yukle("gereksinimler.json")["requirements"]:
        if r["id"] == "JR-26":
            # Konuşmacı atfı gereksinimi: bu sahneler negatif örnek olarak kasıtlı bulunur.
            assert "negatif örnek" in r["source_review"]
            continue
        kullanilan = {p.strip() for p in r["source_examples"].split(";")}
        assert not (kullanilan & dislanan), (r["id"], kullanilan & dislanan)


def test_izlenebilirlik_belgesi_json_ile_ayni_kaynak_listesini_gosterir():
    metin = (ROOT / "docs" / "JARVIS_GEREKSINIM_IZLENEBILIRLIK.md").read_text(encoding="utf-8")
    for r in _yukle("gereksinimler.json")["requirements"]:
        satir = next(l for l in metin.splitlines() if l.startswith(f"| {r['id']} |"))
        assert f"| {r['source_examples']} |" in satir, r["id"]
