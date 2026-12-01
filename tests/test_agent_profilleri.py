"""Agent profili deposunun şema, güvenlik ve kalıcılık kontrolleri."""
import json

import pytest

from app import agent_profilleri


def profil(**changes):
    value = {
        "name": "Araştırmacı",
        "description": "Kaynakları özetler.",
        "instructions": "İstenen konuyu kısa ve kaynaklı biçimde incele.",
    }
    value.update(changes)
    return value


def test_profile_save_update_and_delete_are_persistent(tmp_path):
    path = tmp_path / "profiles.json"
    store = agent_profilleri.AgentProfilDeposu(path)
    created = store.kaydet(profil())
    assert created["id"]
    assert store.listele() == [created]

    reopened = agent_profilleri.AgentProfilDeposu(path)
    changed = reopened.kaydet({**created, "name": "Planlayıcı"})
    assert changed["id"] == created["id"]
    assert len(reopened.listele()) == 1
    assert reopened.listele()[0]["name"] == "Planlayıcı"
    assert reopened.sil(created["id"])
    assert reopened.listele() == []


def test_legacy_profile_without_memory_scope_defaults_to_none(tmp_path):
    path = tmp_path / "profiles.json"
    profile = agent_profilleri.AgentProfilDeposu(path).kaydet(profil())
    profile.pop("memory_scope")
    path.write_text(json.dumps({"schema_version": 1, "profiles": [profile]}), encoding="utf-8")
    loaded = agent_profilleri.AgentProfilDeposu(path).listele()[0]
    assert loaded["memory_scope"] == "none"


def test_legacy_profile_without_approval_tools_defaults_closed(tmp_path):
    path = tmp_path / "profiles.json"
    profile = agent_profilleri.AgentProfilDeposu(path).kaydet(profil())
    profile.pop("approval_tools")
    path.write_text(json.dumps({"schema_version": 1, "profiles": [profile]}), encoding="utf-8")
    loaded = agent_profilleri.AgentProfilDeposu(path).listele()[0]
    assert loaded["approval_tools"] == []


@pytest.mark.parametrize("field,value", [
    ("tool_access", "write"),
    ("tool_access", "read_only"),
    ("max_depth", 1),
    ("api_key", "secret"),
    ("max_output_tokens", 99999),
    ("id", "../escape"),
    ("model_policy", "unknown"),
    ("approval_tools", ["good", "bad;tool"]),
    ("approval_tools", ["duplicate", "duplicate"]),
    ("approval_tools", ["tool"] * 11),
])
def test_profile_rejects_unimplemented_authority_or_invalid_fields(tmp_path, field, value):
    store = agent_profilleri.AgentProfilDeposu(tmp_path / "profiles.json")
    with pytest.raises(agent_profilleri.AgentProfilHatasi):
        store.kaydet(profil(**{field: value}))


def test_profile_persists_explicit_approval_tool_allowlist(tmp_path):
    store = agent_profilleri.AgentProfilDeposu(tmp_path / "profiles.json")
    saved = store.kaydet(profil(approval_tools=["send_email", "calendar_invite"]))
    assert saved["tool_access"] == "none"
    assert saved["approval_tools"] == ["send_email", "calendar_invite"]
    assert agent_profilleri.AgentProfilDeposu(store.path).listele()[0]["approval_tools"] == [
        "send_email", "calendar_invite",
    ]


def test_profile_subagents_require_explicit_bounded_depth(tmp_path):
    store = agent_profilleri.AgentProfilDeposu(tmp_path / "profiles.json")
    with pytest.raises(agent_profilleri.AgentProfilHatasi):
        store.kaydet(profil(allow_subagents=True))
    saved = store.kaydet(profil(allow_subagents=True, max_subagents=2, max_depth=1,
                                subagent_profiles=["worker"]))
    assert saved["max_subagents"] == 2 and saved["max_depth"] == 1
    assert saved["subagent_profiles"] == ["worker"] and saved["allow_paid_subagents"] is False


def test_profile_delegation_rejects_paid_without_allowance_duplicate_or_self(tmp_path):
    store = agent_profilleri.AgentProfilDeposu(tmp_path / "profiles.json")
    with pytest.raises(agent_profilleri.AgentProfilHatasi, match="ücret izinleri"):
        store.kaydet(profil(allow_paid_subagents=True))
    with pytest.raises(agent_profilleri.AgentProfilHatasi, match="benzersiz"):
        store.kaydet(profil(allow_subagents=True, max_subagents=2, max_depth=1,
                            subagent_profiles=["worker", "worker"]))
    with pytest.raises(agent_profilleri.AgentProfilHatasi, match="kendisine"):
        store.kaydet(profil(id="planner", allow_subagents=True, max_subagents=1,
                            max_depth=1, subagent_profiles=["planner"]))


def test_profile_store_rejects_corrupt_or_duplicate_records(tmp_path):
    path = tmp_path / "profiles.json"
    valid = agent_profilleri.AgentProfilDeposu(path).kaydet(profil())
    path.write_text(json.dumps({"schema_version": 1, "profiles": [valid, valid]}), encoding="utf-8")
    with pytest.raises(agent_profilleri.AgentProfilHatasi, match="yinelenen"):
        agent_profilleri.AgentProfilDeposu(path).listele()

