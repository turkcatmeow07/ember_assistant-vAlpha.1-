"""Özel kullanıcı profili konuya göre seçilir ve temiz kurulumda zorunlu değildir."""
import json
from pathlib import Path

import ember
from kullanici.profil_yoneticisi import ProfilYoneticisi


def _profil_olustur(tmp_path):
    profile_dir = tmp_path / "profil"
    profile_dir.mkdir(exist_ok=True)
    docs = [
        ("ad_tercihi", "ad.md", "always", [], "Sencerhan"),
        ("iletisim_tercihleri", "iletisim.md", "always", [], "Türkçe, gereksiz uzun açıklama olmadan"),
        ("kimlik_detaylari", "kimlik.md", "explicit", ["kimlik"], "Resmî kimlik bilgisi"),
        ("hedefler", "hedefler.md", "relevant", ["DGS", "ODTÜ", "hedef"], "DGS ve ODTÜ hedefi"),
        ("calisma_bicimi", "calisma.md", "relevant", ["plan", "çalış"], "Hafif çalışma planı"),
        ("guncel_durum", "durum.md", "relevant", ["DGS", "ODTÜ"], "Güncel eğitim durumu"),
        ("hassas_sinirlar", "hassas.md", "explicit", ["ailem", "aile"], "Aileyle ilgili hassas sınırlar"),
    ]
    entries = []
    for doc_id, filename, visibility, keywords, content in docs:
        (profile_dir / filename).write_text(content, encoding="utf-8")
        entries.append({"id": doc_id, "file": filename, "visibility": visibility,
                        "keywords": keywords, "description": doc_id})
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"schema_version": 1, "documents": entries}), encoding="utf-8")
    return ProfilYoneticisi(index, profile_dir)


def test_profil_yoneticisi_bos_mesajda_yalnizca_hitap_tercihini_secer(tmp_path):
    docs = _profil_olustur(tmp_path).selected_documents("")
    assert [item["id"] for item in docs] == ["ad_tercihi", "iletisim_tercihleri"]
    assert "Sencerhan" in docs[0]["content"]
    assert "Türkçe" in docs[1]["content"]


def test_profil_yoneticisi_dgs_konusunda_hedef_ve_guncel_durumu_secer(tmp_path):
    ids = {item["id"] for item in _profil_olustur(tmp_path).selected_documents("DGS ve ODTÜ hedefim için plan yap")}
    assert "hedefler" in ids
    assert "guncel_durum" in ids
    assert "hassas_sinirlar" not in ids


def test_hassas_profil_yalnizca_kullanici_konuyu_acinca_seciliyor(tmp_path):
    ids = {item["id"] for item in _profil_olustur(tmp_path).selected_documents("Ailemle bu konuyu konuşmak istiyorum")}
    assert "hassas_sinirlar" in ids


def test_profil_manifesti_dizin_disina_cikamaz(tmp_path):
    profile_dir = tmp_path / "profil"
    profile_dir.mkdir()
    outside = tmp_path / "secret.md"
    outside.write_text("gizli", encoding="utf-8")
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"schema_version": 1, "documents": [
        {"id": "x", "file": "../secret.md", "visibility": "always"}
    ]}), encoding="utf-8")
    manager = ProfilYoneticisi(index, profile_dir)
    assert manager.selected_documents("") == []


def test_sistem_isteminde_persona_ve_ayri_yetkinlik_guvenlik_kaynaklari_var():
    metin = ember.sistem_metni("Projeyi analiz et", "sohbet")
    assert "Sen EMBER'sin" in metin
    assert "KİMLİK VE TEMSİL POLİTİKASI" in metin
    assert "EMBER GÜVENLİK POLİTİKASI" in metin
    assert "GERÇEK YETENEK DURUMU" in metin
    assert "KATMAN 2 — MUHAKEME VE KARAR" in metin
    assert "DURUM" in metin


def test_sesli_kanal_kurallari_yalnizca_sesli_kanala_eklenir():
    metin = ember.sistem_metni("Test", "sohbet", kanal="speech")
    assert "KANAL POLİTİKASI — SESLİ ÇIKIŞ" in metin
    text_prompt = ember.sistem_metni("Test", "sohbet", kanal="text")
    assert "KANAL POLİTİKASI — SESLİ ÇIKIŞ" not in text_prompt



def test_persona_dosyasi_yalnizca_karakter_icerir():
    path = Path(__file__).resolve().parents[1] / "app" / "prompts" / "ana_metin.txt"
    persona = path.read_text(encoding="utf-8").casefold()
    yasak_icerik = ("gerçek yetenek durumu", "araç şeması", "api anahtarı", "güvenlik politikası",
                    "kullanıcı profili", "görev yöneticisi", "sqlite", "worldstate", "mikrofon",
                    "yapay zekâ olup olmadığın", "insan olduğunu", "beden", "api bağlantısı",
                    "adının açılımı", "yalnızca sorulursa", "kendini tanıtırken")
    assert all(term not in persona for term in yasak_icerik)
    assert "mizah" in persona and "kendi bakış açın" in persona


def test_iletisim_tercihi_kullanici_profili_olarak_prompta_eklenir(tmp_path, monkeypatch):
    import kullanici.profil_yoneticisi as profile_module
    monkeypatch.setattr(profile_module, "PROFIL_YONETICISI", _profil_olustur(tmp_path))
    prompt = ember.sistem_metni("Bana nasıl cevap vermelisin?", "sohbet")
    assert "KULLANICI PROFİLİ" in prompt
    assert "iletisim_tercihleri" in prompt
    assert "gereksiz uzun açıklama" in prompt.casefold()


def test_profil_saglik_denetimi_manifestteki_tum_dosyalar_icin(tmp_path):
    health = _profil_olustur(tmp_path).health()
    assert health["ok"] is True
    assert health["document_count"] == 7
    assert health["missing"] == []


def test_windows_ayracli_profil_yolu_reddedilir(tmp_path):
    profile_dir = tmp_path / "profil"
    profile_dir.mkdir()
    outside = tmp_path / "secret.md"
    outside.write_text("gizli", encoding="utf-8")
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"schema_version": 1, "documents": [
        {"id": "x", "file": "..\\secret.md", "visibility": "always"}
    ]}), encoding="utf-8")
    manager = ProfilYoneticisi(index, profile_dir)
    assert manager.selected_documents("") == []
    assert manager.health()["ok"] is False


def test_kimlik_ve_temsil_kurallari_personadan_ayri_yuklenir():
    root = Path(__file__).resolve().parents[1]
    policy = (root / "app" / "prompts" / "kimlik_politikasi.txt").read_text(encoding="utf-8")
    persona = (root / "app" / "prompts" / "ana_metin.txt").read_text(encoding="utf-8")
    prompt = ember.sistem_metni("Kendini tanıt", "sohbet")
    assert "Yapay zekâ olup olmadığın doğrudan sorulursa" in policy
    assert "E.M.B.E.R." in policy and "yalnızca sorulursa" in policy
    assert "Yapay zekâ olup olmadığın" not in persona
    assert "KİMLİK VE TEMSİL POLİTİKASI" in prompt


def test_kimlik_ve_guvenlik_politikalari_eksikse_prompt_hazirlanmaz(tmp_path):
    from prompts.builder import PromptBuilder
    app_dir = tmp_path / "app"
    prompt_dir = app_dir / "prompts"
    prompt_dir.mkdir(parents=True)
    (prompt_dir / "ana_metin.txt").write_text("EMBER persona", encoding="utf-8")
    (prompt_dir / "guvenlik_politikasi.txt").write_text("Güvenlik", encoding="utf-8")
    builder = PromptBuilder(app_dir)
    try:
        builder.build()
    except FileNotFoundError as exc:
        assert "kimlik_politikasi.txt" in str(exc)
    else:
        raise AssertionError("Kimlik politikası eksikken sistem istemi oluşturulmamalı.")

    (prompt_dir / "kimlik_politikasi.txt").write_text("Kimlik", encoding="utf-8")
    (prompt_dir / "guvenlik_politikasi.txt").unlink()
    try:
        builder.build()
    except FileNotFoundError as exc:
        assert "guvenlik_politikasi.txt" in str(exc)
    else:
        raise AssertionError("Güvenlik politikası eksikken sistem istemi oluşturulmamalı.")
