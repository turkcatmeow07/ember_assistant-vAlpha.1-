# -*- coding: utf-8 -*-
"""Ses görevleri için sağlayıcı kayıtları ve rol bazlı, kapalı-açık router ayarları.

Bu depo, chat router'ından ayrıdır. API anahtarları ortak Windows Credential
Manager/keyring deposunda tutulur; JSON'da yalnızca secret_ref saklanır.
"""
import json
import re
import threading
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import apiler

APP = Path(__file__).resolve().parent
DOSYA = APP / "data" / "ses_apis.json"
KILIT = threading.RLock()
ROLLER = ("stt", "cleaner", "tts")
YEREL_TURLER = {"vosk", "faster_whisper", "ollama", "ema"}
UZAK_TURLER = {"elevenlabs"}
TUR_ROLLERI = {
    "vosk": {"stt"},
    "faster_whisper": {"stt"},
    "ollama": {"cleaner"},
    "ema": {"tts"},
    "elevenlabs": {"stt", "tts"},
}
ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{1,39}$")


class SesApiHatasi(ValueError):
    pass


def varsayilan():
    return {
        "enabled": False,
        "privacy_mode": "local_only",
        "voice_mode": "voice_chat",
        "providers": [
            {"id": "vosk-local", "name": "Vosk (yerel)", "kind": "vosk", "active": True,
             "settings": {}},
            {"id": "ollama-cleaner", "name": "Ollama temizleyici", "kind": "ollama", "active": True,
             "settings": {"url": "http://127.0.0.1:11434/api/chat", "model": "qwen2.5:0.5b", "timeout_s": 1.5}},
            {"id": "ema-local", "name": "EMA Lightning (yerel)", "kind": "ema", "active": True,
             "settings": {}},
        ],
        "routes": {"stt": ["vosk-local"], "cleaner": ["ollama-cleaner"], "tts": ["ema-local"]},
        "glossary": ["Ember", "DGS", "ODTÜ", "vize", "İskenderun"],
    }


def _oku():
    try:
        value = json.loads(DOSYA.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return varsayilan()
    if not isinstance(value, dict):
        return varsayilan()
    value = {**varsayilan(), **value}
    return value


def _secret_ref(provider_id):
    return f"ses:{provider_id}"


def _yaz(value):
    DOSYA.parent.mkdir(parents=True, exist_ok=True)
    temp = DOSYA.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(DOSYA)


def tum():
    """Gizli anahtarları içermeyen ayar kopyası."""
    with KILIT:
        value = _oku()
        return json.loads(json.dumps(value))


def gorunum():
    """UI için sır maskeli sağlayıcı ve rota görünümü."""
    value = tum()
    providers = []
    for item in value["providers"]:
        row = dict(item)
        ref = row.pop("secret_ref", "")
        row["has_secret"] = bool(apiler.secret_ref_oku(ref)) if ref else False
        row.pop("api_key", None)
        providers.append(row)
    value["providers"] = providers
    return value


def _normalize_provider(item, old=None):
    if not isinstance(item, dict):
        raise SesApiHatasi("Sağlayıcı ayarı nesne olmalı.")
    old = old or {}
    provider_id = str(item.get("id", old.get("id", ""))).strip()
    name = str(item.get("name", old.get("name", ""))).strip()
    kind = str(item.get("kind", old.get("kind", ""))).strip().lower()
    if not ID_RE.fullmatch(provider_id):
        raise SesApiHatasi("Sağlayıcı kimliği 2–40 harf/rakam/çizgi karakteri olmalı.")
    if not name or len(name) > 50:
        raise SesApiHatasi("Sağlayıcı adı boş olamaz ve 50 karakteri geçemez.")
    if kind not in TUR_ROLLERI:
        raise SesApiHatasi("Desteklenmeyen ses sağlayıcısı.")
    settings = item.get("settings", old.get("settings", {}))
    if not isinstance(settings, dict):
        raise SesApiHatasi("Sağlayıcı ayarları nesne olmalı.")
    settings = dict(settings)
    if kind == "ollama":
        url = str(settings.get("url", "http://127.0.0.1:11434/api/chat")).strip()
        parsed_url = urlsplit(url)
        if (parsed_url.scheme.lower() != "http"
                or parsed_url.hostname not in {"localhost", "127.0.0.1", "::1"}
                or parsed_url.username or parsed_url.password
                or parsed_url.query or parsed_url.fragment):
            raise SesApiHatasi("Temizleyici yalnızca localhost Ollama adresini kullanabilir.")
        settings = {"url": url, "model": str(settings.get("model", "qwen2.5:0.5b")).strip(),
                    "timeout_s": 1.5}
        if not settings["model"]:
            raise SesApiHatasi("Ollama temizleyici model adı boş olamaz.")
    elif kind == "elevenlabs":
        settings = {"voice_id": str(settings.get("voice_id", "")).strip(),
                    "stt_model": str(settings.get("stt_model", "scribe_v2")).strip() or "scribe_v2",
                    "tts_model": str(settings.get("tts_model", "eleven_multilingual_v2")).strip()
                    or "eleven_multilingual_v2"}
    else:
        settings = {}
    result = {"id": provider_id, "name": name, "kind": kind,
              "active": item.get("active", old.get("active", True)) is True,
              "settings": settings}
    if old.get("secret_ref"):
        result["secret_ref"] = old["secret_ref"]
    elif kind == "elevenlabs":
        result["secret_ref"] = _secret_ref(provider_id)
    return result


def saglayici_ekle(item):
    with KILIT:
        value = _oku()
        provider = _normalize_provider(item)
        if any(row["id"] == provider["id"] for row in value["providers"]):
            raise SesApiHatasi("Bu sağlayıcı kimliği zaten kayıtlı.")
        key = str(item.get("api_key", "") or "").strip()
        if provider["kind"] == "elevenlabs" and not key:
            raise SesApiHatasi("ElevenLabs API anahtarı gerekli.")
        if key:
            apiler.secret_kaydet(provider["secret_ref"], key)
        value["providers"].append(provider)
        _yaz(value)
        return gorunum()["providers"][-1]


def saglayici_guncelle(provider_id, item):
    with KILIT:
        value = _oku()
        index = next((i for i, row in enumerate(value["providers"]) if row["id"] == provider_id), None)
        if index is None:
            raise SesApiHatasi("Ses sağlayıcısı bulunamadı.")
        old = value["providers"][index]
        if item.get("kind", old["kind"]) != old["kind"]:
            raise SesApiHatasi("Sağlayıcı türü değiştirilemez; yeni sağlayıcı ekleyin.")
        provider = _normalize_provider({**item, "id": provider_id}, old)
        key = str(item.get("api_key", "") or "").strip()
        if provider["kind"] == "elevenlabs" and not provider.get("secret_ref") and not key:
            raise SesApiHatasi("ElevenLabs API anahtarı gerekli.")
        if key:
            apiler.secret_kaydet(provider["secret_ref"], key)
        value["providers"][index] = provider
        _validate(value)
        _yaz(value)
        return gorunum()["providers"][index]


def saglayici_sil(provider_id):
    with KILIT:
        value = _oku()
        row = next((x for x in value["providers"] if x["id"] == provider_id), None)
        if row is None:
            raise SesApiHatasi("Ses sağlayıcısı bulunamadı.")
        value["providers"] = [x for x in value["providers"] if x["id"] != provider_id]
        for role in ROLLER:
            value["routes"][role] = [x for x in value["routes"].get(role, []) if x != provider_id]
        _validate(value)
        _yaz(value)
        apiler.secret_sil(row.get("secret_ref"))


def rota_ata(role, provider_ids):
    if role not in ROLLER or not isinstance(provider_ids, list):
        raise SesApiHatasi("Rol stt/cleaner/tts, sıra da liste olmalı.")
    with KILIT:
        value = _oku()
        value["routes"][role] = [str(x) for x in provider_ids]
        _validate(value)
        _yaz(value)
        return gorunum()


def ayar_guncelle(updates):
    if not isinstance(updates, dict):
        raise SesApiHatasi("Ses ayarları nesne olmalı.")
    with KILIT:
        value = _oku()
        if "enabled" in updates:
            if not isinstance(updates["enabled"], bool):
                raise SesApiHatasi("Ses hattı enabled alanı true/false olmalı.")
            value["enabled"] = updates["enabled"]
        if "privacy_mode" in updates:
            if updates["privacy_mode"] not in ("local_only", "allow_cloud"):
                raise SesApiHatasi("Gizlilik modu local_only ya da allow_cloud olmalı.")
            value["privacy_mode"] = updates["privacy_mode"]
            if updates["privacy_mode"] == "local_only":
                by_id = {row["id"]: row for row in value["providers"]}
                for role in ROLLER:
                    value["routes"][role] = [
                        provider_id for provider_id in value["routes"].get(role, [])
                        if by_id.get(provider_id, {}).get("kind") not in UZAK_TURLER
                    ]
        if "voice_mode" in updates:
            if updates["voice_mode"] not in ("voice_chat", "dictation"):
                raise SesApiHatasi("Ses modu voice_chat ya da dictation olmalı.")
            value["voice_mode"] = updates["voice_mode"]
        if "glossary" in updates:
            glossary = updates["glossary"]
            if not isinstance(glossary, list) or len(glossary) > 200:
                raise SesApiHatasi("Sözlük en fazla 200 terimlik liste olmalı.")
            value["glossary"] = [str(x).strip()[:80] for x in glossary if str(x).strip()]
        _validate(value)
        _yaz(value)
        return gorunum()


def _validate(value):
    providers = value.get("providers")
    routes = value.get("routes")
    if not isinstance(providers, list) or not isinstance(routes, dict):
        raise SesApiHatasi("Ses sağlayıcı veya rota ayarı bozuk.")
    by_id = {row.get("id"): row for row in providers if isinstance(row, dict)}
    if len(by_id) != len(providers):
        raise SesApiHatasi("Sağlayıcı kimlikleri benzersiz olmalı.")
    for role in ROLLER:
        ids = routes.get(role)
        if not isinstance(ids, list) or len(ids) != len(set(ids)):
            raise SesApiHatasi("Her rol için sağlayıcı sırası benzersiz bir liste olmalı.")
        for provider_id in ids:
            row = by_id.get(provider_id)
            if not row or role not in TUR_ROLLERI.get(row.get("kind"), set()):
                raise SesApiHatasi(f"{role} rotasında uygun olmayan sağlayıcı var.")
            if value.get("privacy_mode", "local_only") == "local_only" and row["kind"] in UZAK_TURLER:
                raise SesApiHatasi("Yerel modda bulut sağlayıcısı rotaya eklenemez.")
    if value.get("privacy_mode") not in ("local_only", "allow_cloud"):
        raise SesApiHatasi("Gizlilik modu local_only ya da allow_cloud olmalı.")


def adaylar(role):
    """Rol rotasını sırayla döndürür; local_only bulut sağlayıcıyı fail-closed eler."""
    if role not in ROLLER:
        raise SesApiHatasi("Bilinmeyen ses rolü.")
    value = tum()
    rows = {x["id"]: x for x in value["providers"]}
    result = []
    for provider_id in value["routes"].get(role, []):
        row = rows.get(provider_id)
        if not row or not row.get("active"):
            continue
        if role not in TUR_ROLLERI.get(row.get("kind"), set()):
            continue
        if value["privacy_mode"] == "local_only" and row["kind"] in UZAK_TURLER:
            continue
        result.append(dict(row))
    return result


def api_anahtari(provider):
    ref = provider.get("secret_ref", "")
    return apiler.secret_ref_oku(ref) if ref else ""


def yeni_kimlik():
    return "eleven-" + uuid.uuid4().hex[:8]
