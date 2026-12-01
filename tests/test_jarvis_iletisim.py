from pathlib import Path
import json

from davranis import davranis_profili, iletisim_profili, istem_eki

ROOT = Path(__file__).resolve().parents[1]


def test_crisis_communication_is_terse_and_has_no_humor_or_honorific():
    behavior = davranis_profili("Nefes alamıyorum, acil yardım", "duygusal")
    profile = iletisim_profili("Nefes alamıyorum, acil yardım", behavior)
    assert profile.kayit == "kriz_telemetrisi"
    assert "hitap kullanma" in profile.hitap
    assert "kapalı" in profile.mizah
    assert "önce acil olgu" in profile.bilgi_sirasi


def test_risk_communication_puts_concrete_risk_before_alternative():
    behavior = davranis_profili("Bu dosyayı kalıcı olarak sil", "sohbet")
    profile = iletisim_profili("Bu dosyayı kalıcı olarak sil", behavior)
    assert profile.kayit == "risk_ve_itiraz"
    assert "somut risk" in profile.bilgi_sirasi
    assert "kapalı" in profile.mizah


def test_analytical_communication_separates_evidence_inference_and_unknowns():
    behavior = davranis_profili("Bu mimariyi derinlemesine analiz et", "sohbet")
    profile = iletisim_profili("Bu mimariyi derinlemesine analiz et", behavior)
    assert profile.kayit == "analitik_rapor"
    assert "kanıt/kaynak" in profile.bilgi_sirasi
    assert "varsayımı ayır" in profile.ayrinti
    assert "eksik veriyi" in profile.belirsizlik


def test_operational_communication_distinguishes_started_completed_and_failed():
    behavior = davranis_profili("Bu projeyi entegre et", "sohbet")
    profile = iletisim_profili("Bu projeyi entegre et", behavior)
    assert profile.kayit == "operasyonel"
    assert "başlatıldı, tamamlandı" in profile.belirsizlik
    assert "testle doğrula" in profile.sonraki_adim


def test_communication_policy_is_integrated_into_behavior_prompt():
    prompt = istem_eki("Bu raporu derinlemesine analiz et", "sohbet")
    assert "İLETİŞİM SEÇİMİ — BU TUR İÇİN" in prompt
    assert "analitik_rapor" in prompt
    assert "gerçek veri, yetki veya yetenek oluşturmaz" in prompt


def test_full_jarvis_analysis_and_traceability_registry_are_in_project():
    analysis = ROOT / "references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md"
    registry_path = ROOT / "references/jarvis/gereksinimler.json"
    traceability = ROOT / "docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md"
    assert analysis.is_file() and analysis.stat().st_size > 100_000
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    assert registry["source_scope"]["selected_scenes"] == 93
    assert len(registry["requirements"]) == 28
    assert {item["status"] for item in registry["requirements"]} <= {"partial", "planned"}
    assert traceability.is_file()


def test_persona_remains_character_only_and_does_not_absorb_capability_or_profile_rules():
    persona = (ROOT / "app/prompts/ana_metin.txt").read_text(encoding="utf-8").casefold()
    assert "yetenek kataloğu" not in persona
    assert "kullanıcı profili" not in persona
    assert "araç izin" not in persona
    assert "veritabanı" not in persona


def test_map_documents_all_new_jarvis_files_and_dependency_direction():
    mapping = (ROOT / "map.md").read_text(encoding="utf-8")
    for relative in (
        "app/davranis/iletisim_profili.py",
        "references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md",
        "references/jarvis/gereksinimler.json",
        "docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md",
        "tests/test_jarvis_iletisim.py",
    ):
        assert relative in mapping
    assert "motor.istem_eki()" in mapping
    assert "Gerçek, kaynaklı veri veya yetki üretmek" in mapping


# ---------------------------------------------------------------------------
# Kişilik sürümü 2: referans karakterin ruhu, adı anılmadan işlenir.
# ---------------------------------------------------------------------------
import re

import ember

_REFERANS_ADLARI = ("jarvis", "j.a.r.v.i.s", "iron man", "stark", "tony", "marvel", "pepper", "rhodey")


def test_prompt_referans_adini_icermez_ama_referansi_acikliyor():
    metin = ember.sistem_metni("Kendini tanıt", "sohbet").casefold()
    for ad in _REFERANS_ADLARI:
        assert not re.search(rf"(?<!\w){re.escape(ad)}(?!\w)", metin), ad
    persona = (ROOT / "app/prompts/ana_metin.txt").read_text(encoding="utf-8").casefold()
    assert "kurgu evrenindeki yapay zekâ" in persona          # referans açıklanır
    assert "adını kendiliğinden anmazsın" in persona          # ama adı verilmez
    assert "efendim" in persona and "itaat edersin, susmazsın" in persona


def test_kimlik_politikasi_esini_dogru_ve_kurgusal_yetenek_iddiasiz_sunar():
    pol = (ROOT / "app/prompts/kimlik_politikasi.txt").read_text(encoding="utf-8").casefold()
    assert "inkâr etme" in pol and "kurgusal yeteneklerine sahip olmadığını" in pol
    assert "yorgunluk, uyku" in pol                            # insani durum iddiası yok
    assert "koşulsuz itaat" in pol                             # 'efendim' üsluptur, yetki değil


def test_yedinci_katman_nezaket_ve_onay_dili_isteme_girer():
    ek = istem_eki("Bu dosyayı düzenle", "sohbet")
    assert "KATMAN 7 — NEZAKET, HİTAP VE ONAY DİLİ" in ek
    assert "Peki, efendim" in ek and "EMBER DAVRANIŞ MİMARİSİ — v2.0" in ek


def test_selamlama_karsilama_modunu_secer_ve_gorevi_ezmez():
    assert davranis_profili("Günaydın").mod == "karsilama"
    assert davranis_profili("Nasılsın").mod == "karsilama"
    assert davranis_profili("Selam, bu kodu düzelt").mod == "uygulama"
    assert davranis_profili("Merhaba, planı nasıl yaparız").mod == "analiz"
    ek = istem_eki("Günaydın", "sohbet")
    assert "AKTİF MOD: KARŞILAMA" in ek and "sosyal_protokol" in ek
    assert "durum uydurma" in ek


def test_hassas_ve_kriz_kayitlarinda_efendim_kapali():
    kriz = iletisim_profili("Nefes alamıyorum", davranis_profili("Nefes alamıyorum", "duygusal"))
    assert "hitap kullanma" in kriz.hitap
    hassas = iletisim_profili("Çok yorgunum", davranis_profili("Çok yorgunum", "duygusal"))
    assert "efendim' kullanma" in hassas.hitap and "kapalı" in hassas.mizah


def test_onay_dili_alani_istemde_gorunur():
    ek = istem_eki("Bu projeyi entegre et", "sohbet")
    assert "Onay dili:" in ek and "yapılmamış işi onaylama" in ek


def test_kontrol_efendimi_ikiden_fazlada_isaretler():
    import kontrol
    assert kontrol.kontrol("Derleme bitti, efendim. Testler de geçti.") == []
    assert any("efendim" in s for s in kontrol.kontrol("Tamam, efendim. Peki, efendim. Yapıyorum, efendim."))


def test_hata_cumleleri_dogru_hitap_ve_unlemsiz():
    for cumle in (*ember.HATA_CUMLELERI, *ember.LIMIT_CUMLELERI, ember.ANAHTAR_CUMLESI):
        assert "!" not in cumle
        assert not cumle.casefold().startswith(("elbette", "tabii", "harika", "anladım"))
        assert len(re.findall(r"\befendim\b", cumle, re.I)) <= 1
