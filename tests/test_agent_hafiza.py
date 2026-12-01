"""Profil başına agent notlarının yerel, hassasiyet filtreli ve izole deposu."""
import json

import pytest

from app import agent_hafiza


@pytest.fixture
def private_root(tmp_path, monkeypatch):
    root = tmp_path / "EMBER_Hafiza"
    monkeypatch.setattr(agent_hafiza.kisisel_hafiza, "hafiza_dizini", lambda: root)
    return root


def test_agent_memory_is_stored_outside_project_and_scoped_by_profile(private_root):
    first = agent_hafiza.not_ekle("researcher", "DGS hedefi ODTÜ.")
    agent_hafiza.not_ekle("planner", "DGS hedefi farklı bölüm.")
    assert "ODTÜ" in agent_hafiza.graf_ara("researcher", "DGS hedefi")[0]["metin"]
    assert "farklı bölüm" in agent_hafiza.graf_ara("planner", "DGS hedefi")[0]["metin"]
    assert agent_hafiza.listele("researcher")[0]["id"] == first["id"]
    assert private_root in agent_hafiza._dosya("researcher").parents


@pytest.mark.parametrize("text", [
    "API anahtarı: sk-example", "E-posta: person@example.com", "Şifre: gizli123",
])
def test_agent_memory_rejects_sensitive_text(private_root, text):
    with pytest.raises(agent_hafiza.AgentHafizaHatasi, match="verisi hafızaya yazılamaz"):
        agent_hafiza.not_ekle("researcher", text)
    assert agent_hafiza.listele("researcher") == []


def test_agent_memory_uses_append_only_tombstone_for_delete(private_root):
    note = agent_hafiza.not_ekle("researcher", "DGS tekrar planı")
    assert agent_hafiza.not_sil("researcher", note["id"])
    assert not agent_hafiza.not_sil("researcher", note["id"])
    assert agent_hafiza.listele("researcher") == []
    rows = [json.loads(line) for line in agent_hafiza._dosya("researcher").read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["deleted"] is True


def test_deleting_profile_removes_its_private_memory_file(private_root):
    agent_hafiza.not_ekle("researcher", "DGS çalışma planı")
    path = agent_hafiza._dosya("researcher")
    assert path.exists()
    agent_hafiza.profili_sil("researcher")
    assert not path.exists()


def test_agent_memory_rejects_unsafe_profile_ids_and_empty_notes(private_root):
    with pytest.raises(agent_hafiza.AgentHafizaHatasi):
        agent_hafiza.not_ekle("../escape", "not")
    with pytest.raises(agent_hafiza.AgentHafizaHatasi, match="Boş not"):
        agent_hafiza.not_ekle("researcher", "  ")
    assert list(private_root.glob("**/*")) == []
