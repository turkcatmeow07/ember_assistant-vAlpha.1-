from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_map_has_binding_persona_capability_profile_and_dependency_rules():
    mapping = (ROOT / "map.md").read_text(encoding="utf-8")
    required = (
        "Bağlayıcı mimari kuralları",
        "yalnızca persona dosyasıdır",
        "Yetenek tanımı ile gerçek yetenek durumu ayrıdır",
        "Kullanıcı kimliği ile Ember kişiliği ayrıdır",
        "Dosya bağımlılık ve veri akışı tablosu",
        "Girdisi / kaynağı",
        "Çağıran",
    )
    assert all(term.casefold() in mapping.casefold() for term in required)


def test_map_links_public_runtime_and_documents_private_profile_as_optional():
    mapping = (ROOT / "map.md").read_text(encoding="utf-8")
    for relative in (
        "app/prompts/builder.py",
        "app/prompts/runtime_core.txt",
        "app/prompts/kimlik_politikasi.txt",
        "app/cekirdek/zaman.py",
        "app/cekirdek/yetenek_kaydi.py",
        "app/config/yetenekler.json",
        "app/kullanici/profil_yoneticisi.py",
        "app/kisisel_hafiza.py",
        "app/araclar/hafiza.py",
    ):
        assert relative in mapping
        assert (ROOT / relative).is_file()
    assert "app/kullanici/profil/*.md" in mapping


def test_map_test_inventory_covers_every_test_file():
    mapping = (ROOT / "map.md").read_text(encoding="utf-8")
    test_files = sorted((ROOT / "tests").glob("test_*.py"))
    assert test_files, "Test envanteri boş olamaz."
    for test_file in test_files:
        relative = test_file.relative_to(ROOT).as_posix()
        assert relative in mapping, f"Yeni test dosyası map.md içinde eşleştirilmemiş: {relative}"


def test_map_dependency_contract_includes_single_responsibility_and_verification_fields():
    mapping = (ROOT / "map.md").read_text(encoding="utf-8")
    required = (
        "Yan etki / kalıcılık",
        "Test karşılığı",
        "Tek sorumluluk ≠ her fonksiyona ayrı dosya",
        "12.3 Test dosyası → doğruladığı bileşen haritası",
    )
    assert all(term.casefold() in mapping.casefold() for term in required)


def test_private_profile_is_excluded_from_git_and_graphify_indexes():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    graphifyignore = (ROOT / ".graphifyignore").read_text(encoding="utf-8")
    private_rule = "app/kullanici/profil/*.md"
    assert private_rule in gitignore
    assert private_rule in graphifyignore
