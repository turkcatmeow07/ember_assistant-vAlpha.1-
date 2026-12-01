"""Yetenek envanteri gerçek durumla eşleşir; manifest tek başına yetki oluşturmaz."""
import json
from pathlib import Path

from cekirdek.yetenek_kaydi import YetenekKaydi


def test_manifestte_yetenek_kimlikleri_tekil_ve_tanimli():
    path = Path(__file__).resolve().parents[1] / "app" / "config" / "yetenekler.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = [item["id"] for item in data["capabilities"]]
    assert len(ids) == len(set(ids))
    assert "llm.text_chat" in ids
    assert "mobile.remote_access" in ids
    assert "reminders.delivery" in ids


def test_araçlar_yalnizca_verildigi_turda_kullanilabilir_gorunur():
    registry = YetenekKaydi()
    unavailable = registry.snapshot(tools_for_turn=False)
    available = registry.snapshot(tools_for_turn=True)
    before = next(x for x in unavailable["capabilities"] if x["id"] == "tools.current_turn")
    after = next(x for x in available["capabilities"] if x["id"] == "tools.current_turn")
    assert before["status"] == "not_exposed_this_turn"
    assert after["status"] == "available"


def test_takvim_e_posta_ve_spotify_manifestte_var_diye_kullanilabilir_olmaz():
    registry = YetenekKaydi()
    snapshot = registry.snapshot()
    by_id = {x["id"]: x for x in snapshot["capabilities"]}
    for name in ("integrations.calendar", "integrations.email", "integrations.spotify"):
        assert by_id[name]["status"] == "not_implemented"


def test_yetenek_istem_eki_durum_kurallarini_aciklar():
    text = YetenekKaydi().prompt_block(tools_for_turn=False)
    assert "GERÇEK YETENEK DURUMU" in text
    assert "YETENEK KURALI" in text
    assert "canlı bağlantı doğrulanmadı" in text



def test_kullanici_profili_yalnizca_butun_belgeler_varsa_hazir_sayilir(tmp_path):
    app_dir = tmp_path / "app"
    user_dir = app_dir / "kullanici"
    profile_dir = user_dir / "profil"
    profile_dir.mkdir(parents=True)
    (user_dir / "profil_yoneticisi.py").write_text("# marker", encoding="utf-8")
    (profile_dir / "one.md").write_text("ad", encoding="utf-8")
    (user_dir / "profil_index.json").write_text(json.dumps({"schema_version": 1, "documents": [
        {"id": "one", "file": "one.md", "visibility": "always"},
        {"id": "two", "file": "two.md", "visibility": "explicit", "keywords": ["aile"]}
    ]}), encoding="utf-8")
    registry = YetenekKaydi(app_dir=app_dir)
    status, evidence = registry._check("user_profile", tools_for_turn=False)
    assert status == "requires_setup"
    assert "two" in evidence


def test_llm_saglayici_yalnizca_anahtar_var_diye_canli_baglandi_sayilmaz(monkeypatch):
    import apiler
    monkeypatch.setattr(apiler, "var_mi", lambda: True)
    status, evidence = YetenekKaydi()._check("llm_provider", tools_for_turn=False)
    assert status == "configured_unverified"
    assert "canlı ağ/API çağrısı" in evidence


def test_manifestteki_tum_yetenekler_bilinen_denetcilerle_eslesir():
    path = Path(__file__).resolve().parents[1] / "app" / "config" / "yetenekler.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    registry = YetenekKaydi()
    loaded = registry._manifest()
    assert len(loaded) == len(raw["capabilities"])
    assert [item["id"] for item in loaded] == [item["id"] for item in raw["capabilities"]]
