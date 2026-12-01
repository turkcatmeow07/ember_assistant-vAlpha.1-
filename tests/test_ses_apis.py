# -*- coding: utf-8 -*-
"""Ses sağlayıcı deposu ve rol bazlı gizlilik kuralları."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import apiler  # noqa: E402
import ses_apis  # noqa: E402


class MemoryKeyring:
    priority = 1

    def __init__(self):
        self.values = {}

    def get_keyring(self):
        return self

    def set_password(self, service, username, password):
        self.values[(service, username)] = password

    def get_password(self, service, username):
        return self.values.get((service, username))

    def delete_password(self, service, username):
        self.values.pop((service, username), None)


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(ses_apis, "DOSYA", tmp_path / "data" / "ses_apis.json")
    monkeypatch.setattr(apiler, "_keyring", MemoryKeyring())


def test_defaults_are_local_and_roles_have_independent_routes():
    settings = ses_apis.tum()
    assert settings["privacy_mode"] == "local_only"
    assert settings["routes"] == {
        "stt": ["vosk-local"],
        "cleaner": ["ollama-cleaner"],
        "tts": ["ema-local"],
    }
    assert [x["kind"] for x in ses_apis.adaylar("stt")] == ["vosk"]


def test_multiple_stt_providers_can_be_ordered_without_mixing_chat_router():
    ses_apis.saglayici_ekle({"id": "vosk-backup", "name": "Vosk yedek", "kind": "vosk"})
    ses_apis.rota_ata("stt", ["vosk-backup", "vosk-local"])
    assert [x["id"] for x in ses_apis.adaylar("stt")] == ["vosk-backup", "vosk-local"]


def test_local_only_rejects_remote_provider_from_every_route():
    ses_apis.saglayici_ekle({
        "id": "eleven-main", "name": "ElevenLabs", "kind": "elevenlabs",
        "api_key": "secret-value-123456", "settings": {"voice_id": "voice-1"},
    })
    with pytest.raises(ses_apis.SesApiHatasi, match="Yerel modda bulut"):
        ses_apis.rota_ata("tts", ["eleven-main", "ema-local"])
    assert "eleven-main" not in [x["id"] for x in ses_apis.adaylar("tts")]


def test_cloud_route_requires_explicit_allow_cloud_and_keeps_key_out_of_json():
    ses_apis.saglayici_ekle({
        "id": "eleven-main", "name": "ElevenLabs", "kind": "elevenlabs",
        "api_key": "secret-value-123456", "settings": {"voice_id": "voice-1"},
    })
    ses_apis.ayar_guncelle({"privacy_mode": "allow_cloud"})
    ses_apis.rota_ata("tts", ["eleven-main", "ema-local"])
    assert [x["id"] for x in ses_apis.adaylar("tts")] == ["eleven-main", "ema-local"]
    raw = ses_apis.DOSYA.read_text(encoding="utf-8")
    assert "secret-value-123456" not in raw
    assert "secret-value-123456" not in json.dumps(ses_apis.gorunum())
    assert ses_apis.api_anahtari(ses_apis.adaylar("tts")[0]) == "secret-value-123456"


def test_cleaner_rejects_non_local_ollama_address():
    for url in ("https://example.com/api/chat", "http://localhost.evil/api/chat",
                "http://127.0.0.1.evil/api/chat", "http://user@localhost/api/chat"):
        with pytest.raises(ses_apis.SesApiHatasi, match="yalnızca localhost"):
            ses_apis.saglayici_ekle({
                "id": "ollama-remote", "name": "Yanlış Ollama", "kind": "ollama",
                "settings": {"url": url, "model": "small"},
            })


def test_cloud_key_is_deleted_with_provider():
    row = ses_apis.saglayici_ekle({
        "id": "eleven-main", "name": "ElevenLabs", "kind": "elevenlabs",
        "api_key": "secret-value-123456",
    })
    assert row["has_secret"] is True
    ses_apis.saglayici_sil("eleven-main")
    assert apiler.secret_ref_oku("ses:eleven-main") == ""


def test_invalid_voice_mode_and_role_are_rejected():
    with pytest.raises(ses_apis.SesApiHatasi, match="Ses modu"):
        ses_apis.ayar_guncelle({"voice_mode": "auto-send-everything"})
    with pytest.raises(ses_apis.SesApiHatasi, match="stt/cleaner/tts"):
        ses_apis.rota_ata("chat", ["vosk-local"])
