# -*- coding: utf-8 -*-
"""Kullanıcı tarafından yönetilen, profil başına izole agent notları."""
from __future__ import annotations

import json
import os
import re
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import kisisel_hafiza

MAX_NOT = 1200
MAX_KAYIT = 1000
_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
_KILIT = threading.RLock()


class AgentHafizaHatasi(ValueError):
    """Agent hafıza girdisi veya deposu geçersiz olduğunda kullanılır."""


def _profil_id(profile_id: str) -> str:
    if not isinstance(profile_id, str) or not _ID.fullmatch(profile_id):
        raise AgentHafizaHatasi("Agent profili geçersiz.")
    return profile_id


def _dosya(profile_id: str) -> Path:
    profile_id = _profil_id(profile_id)
    root = kisisel_hafiza.hafiza_dizini().resolve()
    root.mkdir(parents=True, exist_ok=True)
    agents_dir = root / "agents"
    if agents_dir.exists():
        if agents_dir.is_symlink():
            raise AgentHafizaHatasi("Agent hafıza kök klasörü sembolik bağlantı olamaz.")
        agents_dir = agents_dir.resolve()
        try:
            agents_dir.relative_to(root)
        except ValueError as exc:
            raise AgentHafizaHatasi("Agent hafıza klasörü güvenli konumda değil.") from exc
    else:
        agents_dir.mkdir()
    directory = agents_dir / profile_id
    if directory.exists():
        if directory.is_symlink():
            raise AgentHafizaHatasi("Agent hafıza klasörü sembolik bağlantı olamaz.")
        directory = directory.resolve()
    else:
        directory.mkdir()
    resolved = directory.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise AgentHafizaHatasi("Agent hafıza klasörü güvenli konumda değil.") from exc
    path = resolved / "notlar.jsonl"
    if path.is_symlink():
        raise AgentHafizaHatasi("Agent hafıza dosyası sembolik bağlantı olamaz.")
    return path


def _oku(profile_id: str) -> list[dict[str, Any]]:
    path = _dosya(profile_id)
    if not path.exists():
        return []
    latest: dict[str, dict[str, Any]] = {}
    deleted: set[str] = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            continue
        note_id = row["id"]
        if row.get("deleted") is True:
            deleted.add(note_id)
        elif isinstance(row.get("metin"), str):
            latest[note_id] = row
    return [row for note_id, row in latest.items() if note_id not in deleted
            and not any(pattern.search(row["metin"]) for pattern in kisisel_hafiza._HASSAS_DESENLER)]


def listele(profile_id: str, adet: int = 100) -> list[dict[str, Any]]:
    if isinstance(adet, bool) or not isinstance(adet, int) or not 1 <= adet <= 100:
        raise AgentHafizaHatasi("Not sayısı 1-100 arasında olmalı.")
    with _KILIT:
        return [{"id": row["id"], "created_at": row.get("created_at", ""), "text": row["metin"]}
                for row in reversed(_oku(profile_id)[-adet:])]


def not_ekle(profile_id: str, text: str) -> dict[str, Any]:
    profile_id = _profil_id(profile_id)
    if not isinstance(text, str):
        raise AgentHafizaHatasi("Not metin olmalı.")
    text = " ".join(text.split())[:MAX_NOT]
    if not text:
        raise AgentHafizaHatasi("Boş not eklenmez.")
    if any(pattern.search(text) for pattern in kisisel_hafiza._HASSAS_DESENLER):
        raise AgentHafizaHatasi("Şifre, API anahtarı, iletişim veya kimlik verisi hafızaya yazılamaz.")
    with _KILIT:
        if len(_oku(profile_id)) >= MAX_KAYIT:
            raise AgentHafizaHatasi("Bu agent hafızası kayıt sınırına ulaştı.")
        created = datetime.now().astimezone().isoformat(timespec="seconds")
        row = {"id": uuid.uuid4().hex[:12], "created_at": created, "t": created, "metin": text}
        path = _dosya(profile_id)
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return {"id": row["id"], "created_at": row["created_at"], "text": row["metin"]}


def not_sil(profile_id: str, note_id: str) -> bool:
    profile_id = _profil_id(profile_id)
    if not isinstance(note_id, str) or not re.fullmatch(r"[0-9a-f]{12}", note_id):
        raise AgentHafizaHatasi("Not kimliği geçersiz.")
    with _KILIT:
        if not any(row["id"] == note_id for row in _oku(profile_id)):
            return False
        path = _dosya(profile_id)
        row = {"id": note_id, "deleted": True,
               "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    return True


def profili_sil(profile_id: str) -> None:
    """Remove a profile's private note file when the user deletes that profile."""
    profile_id = _profil_id(profile_id)
    root = kisisel_hafiza.hafiza_dizini().resolve()
    agents_dir = root / "agents"
    raw_directory = agents_dir / profile_id
    if agents_dir.is_symlink() or raw_directory.is_symlink():
        raise AgentHafizaHatasi("Agent hafıza klasörü sembolik bağlantı olamaz.")
    directory = raw_directory.resolve()
    try:
        directory.relative_to(root)
    except ValueError as exc:
        raise AgentHafizaHatasi("Agent hafıza klasörü güvenli konumda değil.") from exc
    with _KILIT:
        if not directory.exists():
            return
        children = list(directory.iterdir())
        if any(child.name != "notlar.jsonl" or not child.is_file() for child in children):
            raise AgentHafizaHatasi("Agent hafıza klasöründe beklenmeyen dosya var.")
        for child in children:
            child.unlink()
        directory.rmdir()


def graf_ara(profile_id: str, task: str, adet: int = 3) -> list[dict[str, Any]]:
    """Search only this profile's notes with the shared-memory graph ranking."""
    _profil_id(profile_id)
    if not isinstance(task, str):
        raise AgentHafizaHatasi("Görev metni geçersiz.")
    with _KILIT:
        notes = _oku(profile_id)
    return kisisel_hafiza.graf_ara(task, adet=adet, kayitlar=notes)
