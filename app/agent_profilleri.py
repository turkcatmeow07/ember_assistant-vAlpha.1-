# -*- coding: utf-8 -*-
"""Kullanıcı tarafından düzenlenen agent profilleri için güvenli JSON deposu.

Bu modül profilleri saklar; agent çalıştırmaz ve profil metnini yetki olarak
yorumlamaz. Gerçek araç ve model izinleri yürütme katmanında uygulanmalıdır.
"""
from __future__ import annotations

import json
import os
import re
import threading
import uuid
from pathlib import Path
from typing import Any

DOSYA = Path(__file__).resolve().parent / "data" / "agent_profilleri.json"
_KILIT = threading.RLock()
_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
_ARAC_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_MODEL_POLITIKALARI = {"inherit", "free_first", "free_only"}
_BELLEK_KAPSAMLARI = {"none", "shared", "agent"}


class AgentProfilHatasi(ValueError):
    """Profil verisi veya depo işlemi geçersiz olduğunda kullanılır."""


def _varsayilan() -> dict[str, Any]:
    return {"schema_version": 1, "profiles": []}


def _sinirli_metin(value: Any, alan: str, limit: int, *, bos: bool = False) -> str:
    if not isinstance(value, str):
        raise AgentProfilHatasi(f"{alan} metin olmalı.")
    value = value.strip()
    if (not bos and not value) or len(value) > limit:
        raise AgentProfilHatasi(f"{alan} boş olamaz ve en fazla {limit} karakter olabilir.")
    return value


def _profil_temizle(value: Any, *, mevcut_id: str | None = None) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise AgentProfilHatasi("Agent profili JSON nesnesi olmalı.")
    izinli = {
        "id", "name", "description", "instructions", "enabled", "model_policy",
        "tool_access", "approval_tools", "memory_scope", "allow_subagents", "max_subagents", "max_depth",
        "subagent_profiles", "allow_paid_subagents",
        "max_duration_seconds", "max_output_tokens",
    }
    if set(value) - izinli:
        raise AgentProfilHatasi("Agent profilinde desteklenmeyen alan var.")

    profile_id = str(value.get("id") or mevcut_id or uuid.uuid4().hex[:12]).strip().lower()
    if not _ID.fullmatch(profile_id):
        raise AgentProfilHatasi("Agent kimliği yalnızca küçük harf, sayı, tire ve alt çizgi içerebilir.")
    if mevcut_id and profile_id != mevcut_id:
        raise AgentProfilHatasi("Güncellemede agent kimliği değiştirilemez.")

    enabled = value.get("enabled", True)
    if not isinstance(enabled, bool):
        raise AgentProfilHatasi("enabled true veya false olmalı.")
    model_policy = value.get("model_policy", "inherit")
    if not isinstance(model_policy, str) or model_policy not in _MODEL_POLITIKALARI:
        raise AgentProfilHatasi("model_policy inherit, free_first veya free_only olmalı.")
    tool_access = value.get("tool_access", "none")
    if tool_access != "none":
        raise AgentProfilHatasi("Bu aşamada agent profillerinde araç erişimi kapalı olmalı.")
    approval_tools = value.get("approval_tools", [])
    if (not isinstance(approval_tools, list) or len(approval_tools) > 10
            or any(not isinstance(tool, str) or not _ARAC_ID.fullmatch(tool) for tool in approval_tools)
            or len(set(approval_tools)) != len(approval_tools)):
        raise AgentProfilHatasi("approval_tools en fazla 10 benzersiz araç kimliği içermeli.")
    memory_scope = value.get("memory_scope", "none")
    if not isinstance(memory_scope, str) or memory_scope not in _BELLEK_KAPSAMLARI:
        raise AgentProfilHatasi("memory_scope none, shared veya agent olmalı.")
    allow_subagents = value.get("allow_subagents", False)
    if not isinstance(allow_subagents, bool):
        raise AgentProfilHatasi("allow_subagents true veya false olmalı.")
    allow_paid_subagents = value.get("allow_paid_subagents", False)
    if not isinstance(allow_paid_subagents, bool):
        raise AgentProfilHatasi("allow_paid_subagents true veya false olmalı.")
    subagent_profiles = value.get("subagent_profiles", [])
    if (not isinstance(subagent_profiles, list) or len(subagent_profiles) > 3
            or any(not isinstance(item, str) or not _ID.fullmatch(item) for item in subagent_profiles)
            or len(set(subagent_profiles)) != len(subagent_profiles)):
        raise AgentProfilHatasi("subagent_profiles en fazla 3 benzersiz agent kimliği içermeli.")
    if profile_id in subagent_profiles:
        raise AgentProfilHatasi("Agent kendisine görev devredemez.")

    sayilar = {
        "max_subagents": (0, 3, 0),
        "max_depth": (0, 2, 0),
        "max_duration_seconds": (1, 120, 30),
        "max_output_tokens": (128, 2000, 800),
    }
    values: dict[str, int] = {}
    for key, (minimum, maximum, default) in sayilar.items():
        raw = value.get(key, default)
        if isinstance(raw, bool) or not isinstance(raw, int) or not minimum <= raw <= maximum:
            raise AgentProfilHatasi(f"{key} {minimum}-{maximum} aralığında tam sayı olmalı.")
        values[key] = raw
    if not allow_subagents and (values["max_subagents"] or values["max_depth"]):
        raise AgentProfilHatasi("Subagent kapalıyken max_subagents ve max_depth sıfır olmalı.")
    if not allow_subagents and (subagent_profiles or allow_paid_subagents):
        raise AgentProfilHatasi("Subagent kapalıyken alt agent ve ücret izinleri boş olmalı.")
    if allow_subagents and (values["max_subagents"] < 1 or values["max_depth"] < 1):
        raise AgentProfilHatasi("Subagent açıkken alt agent ve derinlik sınırı en az 1 olmalı.")
    if allow_subagents and not subagent_profiles:
        raise AgentProfilHatasi("Subagent açıkken en az bir alt agent profili seçilmeli.")

    return {
        "id": profile_id,
        "name": _sinirli_metin(value.get("name"), "name", 60),
        "description": _sinirli_metin(value.get("description", ""), "description", 240, bos=True),
        "instructions": _sinirli_metin(value.get("instructions"), "instructions", 3000),
        "enabled": enabled,
        "model_policy": model_policy,
        "tool_access": "none",
        "approval_tools": approval_tools,
        "memory_scope": memory_scope,
        "allow_subagents": allow_subagents,
        "subagent_profiles": subagent_profiles,
        "allow_paid_subagents": allow_paid_subagents,
        **values,
    }


class AgentProfilDeposu:
    """Sıkı şema doğrulaması ve atomik yazmayla profilleri saklar."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else DOSYA
        self._lock = threading.RLock()

    def _oku(self) -> dict[str, Any]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            return _varsayilan()
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentProfilHatasi("Agent profilleri okunamadı.") from exc
        if not isinstance(raw, dict) or raw.get("schema_version") != 1 or not isinstance(raw.get("profiles"), list):
            raise AgentProfilHatasi("Agent profili deposunun biçimi geçersiz.")
        profiles = []
        ids = set()
        for row in raw["profiles"]:
            profile = _profil_temizle(row)
            if profile["id"] in ids:
                raise AgentProfilHatasi("Agent profili deposunda yinelenen kimlik var.")
            ids.add(profile["id"])
            profiles.append(profile)
        return {"schema_version": 1, "profiles": profiles}

    def _yaz(self, profiles: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        try:
            temporary.write_text(json.dumps({"schema_version": 1, "profiles": profiles},
                                            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError as exc:
            raise AgentProfilHatasi("Agent profilleri kaydedilemedi.") from exc
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

    def listele(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._oku()["profiles"]

    def kaydet(self, value: Any) -> dict[str, Any]:
        with self._lock:
            profiles = self._oku()["profiles"]
            incoming_id = value.get("id") if isinstance(value, dict) else None
            mevcut = next((p for p in profiles if p["id"] == incoming_id), None)
            profile = _profil_temizle(value, mevcut_id=mevcut["id"] if mevcut else None)
            for index, old in enumerate(profiles):
                if old["id"] == profile["id"]:
                    profiles[index] = profile
                    break
            else:
                profiles.append(profile)
            self._yaz(profiles)
            return profile

    def sil(self, profile_id: str) -> bool:
        profile_id = str(profile_id or "").strip().lower()
        if not _ID.fullmatch(profile_id):
            raise AgentProfilHatasi("Agent kimliği geçersiz.")
        with self._lock:
            profiles = self._oku()["profiles"]
            updated = [p for p in profiles if p["id"] != profile_id]
            if len(updated) == len(profiles):
                return False
            self._yaz(updated)
            return True


DEPO = AgentProfilDeposu()
