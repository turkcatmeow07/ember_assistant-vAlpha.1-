# -*- coding: utf-8 -*-
"""Ses router'ında güvenli temizleme ve sessiz ham transcript fallback'i."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import apiler  # noqa: E402
import ses_apis  # noqa: E402
import ses_router  # noqa: E402


class MemoryKeyring:
    priority = 1

    def get_keyring(self):
        return self

    def set_password(self, service, username, password):
        pass

    def get_password(self, service, username):
        return None

    def delete_password(self, service, username):
        pass


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(ses_apis, "DOSYA", tmp_path / "ses_apis.json")
    monkeypatch.setattr(apiler, "_keyring", MemoryKeyring())
    ses_router.GUNLUK.clear()


def test_cleaner_returns_local_model_output_and_logs_provider(monkeypatch):
    ses_apis.ayar_guncelle({"enabled": True})
    monkeypatch.setattr(ses_router, "_ollama_clean", lambda provider, text, glossary: "Pazar.")
    result = ses_router.clean_transcript("Cuma yok pardon pazar")
    assert result["text"] == "Pazar."
    assert result["fallback"] is False
    assert ses_router.GUNLUK[-1]["saglayici"] == "ollama-cleaner"
    assert "Cuma" not in str(ses_router.GUNLUK)


@pytest.mark.parametrize("output", ["", "x" * 40])
def test_cleaner_rejects_empty_or_too_long_output_and_returns_raw(monkeypatch, output):
    ses_apis.ayar_guncelle({"enabled": True})
    monkeypatch.setattr(ses_router, "_ollama_clean", lambda provider, text, glossary: output)
    raw = "Kısa bir cümle"
    result = ses_router.clean_transcript(raw)
    assert result["text"] == raw
    assert result["fallback"] is True
    assert ses_router.GUNLUK[-1]["saglayici"] == "ham_metne_donus"


def test_cleaner_failure_falls_back_to_raw_and_records_failure(monkeypatch):
    ses_apis.ayar_guncelle({"enabled": True})

    def fail(*args):
        raise TimeoutError("timeout")

    monkeypatch.setattr(ses_router, "_ollama_clean", fail)
    result = ses_router.clean_transcript("Deneme transcript")
    assert result["text"] == "Deneme transcript"
    assert result["fallback"] is True
    assert any(row["saglayici"] == "ham_metne_donus" for row in ses_router.GUNLUK)


def test_disabled_pipeline_is_passthrough():
    result = ses_router.clean_transcript("  Ember   burada. ")
    assert result == {"text": "Ember burada.", "provider": "passthrough", "ms": 0, "fallback": False}


def test_provider_test_blocks_cloud_while_local_only(monkeypatch):
    ses_apis.saglayici_ekle({
        "id": "eleven-main", "name": "ElevenLabs", "kind": "elevenlabs",
        "api_key": "secret", "settings": {"voice_id": "voice"},
    })
    def unexpected(*args, **kwargs):
        raise AssertionError("local_only must not make a network request")
    monkeypatch.setattr(ses_router.urllib.request, "urlopen", unexpected)
    result = ses_router.saglayici_testi("eleven-main")
    assert result["ok"] is False
    assert "allow_cloud" in result["mesaj"]


def test_elevenlabs_provider_test_uses_non_synthesis_auth_endpoint(monkeypatch):
    ses_apis.saglayici_ekle({
        "id": "eleven-main", "name": "ElevenLabs", "kind": "elevenlabs",
        "api_key": "secret", "settings": {"voice_id": "voice"},
    })
    ses_apis.ayar_guncelle({"privacy_mode": "allow_cloud"})
    monkeypatch.setattr(ses_apis, "api_anahtari", lambda provider: "secret")
    seen = {}

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, size=-1):
            return b"{}"

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["key"] = request.get_header("Xi-api-key")
        seen["timeout"] = timeout
        return Response()

    monkeypatch.setattr(ses_router.urllib.request, "urlopen", fake_urlopen)
    result = ses_router.saglayici_testi("eleven-main")
    assert result["ok"] is True
    assert seen == {"url": "https://api.elevenlabs.io/v1/user", "key": "secret", "timeout": 4}
    assert "secret" not in str(result) and "secret" not in str(ses_router.GUNLUK)
