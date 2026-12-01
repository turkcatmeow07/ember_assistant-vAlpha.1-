# -*- coding: utf-8 -*-
"""Local, one-shot approval queue for explicitly registered approval tools.

Agent profiles cannot call this module directly. The local API is the human
decision surface; callers that create proposals must do so from trusted runtime
code after the central agent permission check.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import inspect
import re
import threading
import time
import uuid
from typing import Any

import araclar.kayit as arac_kaydi
import agent_izin
import agent_profilleri
from cekirdek import CORE
from cekirdek.event_bus import Event

BEKLEME_SANIYE = 120
MAX_BEKLEYEN = 20
MAX_TARIHCE = 200
MAX_ESZAMANLI = 2
MAX_ARGUMAN_KARAKTER = 12000
_ID = re.compile(r"^[a-f0-9]{32}$")
_KILIT = threading.RLock()
_YURUTUCU = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ember-onay")
_ISLEMLER: dict[str, dict[str, Any]] = {}


class OnayHatasi(ValueError):
    """Proposal rejected, expired, or already consumed."""


class AraçİptalEdildi(Exception):
    """Raised by a cooperative tool after honoring its cancellation event."""


class OnayDenetimHatasi(RuntimeError):
    """The operation ran, but its final audit record could not be persisted."""


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def _tip_uygun(value: Any, kind: str) -> bool:
    return {
        "object": lambda: isinstance(value, dict),
        "array": lambda: isinstance(value, list),
        "string": lambda: isinstance(value, str),
        "integer": lambda: isinstance(value, int) and not isinstance(value, bool),
        "number": lambda: isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": lambda: isinstance(value, bool),
        "null": lambda: value is None,
    }.get(kind, lambda: False)()


def _sema_dogrula(value: Any, schema: dict[str, Any], path: str = "argüman") -> None:
    """Validate a deliberately small JSON Schema subset; unknown constraints fail closed."""
    allowed = {
        "type", "properties", "required", "additionalProperties", "enum",
        "minimum", "maximum", "minLength", "maxLength", "pattern",
        "items", "minItems", "maxItems", "description", "title",
    }
    if not isinstance(schema, dict) or set(schema) - allowed:
        raise OnayHatasi(f"{path}: desteklenmeyen parametre şeması.")
    kind = schema.get("type")
    if kind and not _tip_uygun(value, kind):
        raise OnayHatasi(f"{path}: beklenen tür {kind}.")
    if "enum" in schema and value not in schema["enum"]:
        raise OnayHatasi(f"{path}: izin verilen seçeneklerden biri olmalı.")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        if not isinstance(props, dict):
            raise OnayHatasi(f"{path}: bozuk nesne şeması.")
        missing = [name for name in schema.get("required", []) if name not in value]
        if missing:
            raise OnayHatasi(f"{path}: zorunlu alan eksik.")
        if schema.get("additionalProperties", False) is False and set(value) - set(props):
            raise OnayHatasi(f"{path}: şemada olmayan alan var.")
        for name, item in value.items():
            if name in props:
                _sema_dogrula(item, props[name], f"{path}.{name}")
    elif isinstance(value, list):
        if "items" not in schema:
            raise OnayHatasi(f"{path}: öğe şeması tanımlı değil.")
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 100):
            raise OnayHatasi(f"{path}: liste boyutu sınır dışında.")
        for index, item in enumerate(value):
            _sema_dogrula(item, schema["items"], f"{path}[{index}]")
    elif isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 8000):
            raise OnayHatasi(f"{path}: metin boyutu sınır dışında.")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            raise OnayHatasi(f"{path}: biçim geçersiz.")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < schema.get("minimum", float("-inf")) or value > schema.get("maximum", float("inf")):
            raise OnayHatasi(f"{path}: sayı sınır dışında.")


def _arac_bul(tool_id: str):
    with arac_kaydi.KILIT:
        tool = arac_kaydi.ARACLAR.get(tool_id)
    if tool is None or tool.risk != arac_kaydi.ONAY:
        raise OnayHatasi("Bu araç için kullanıcı onaylı çalışma tanımlı değil.")
    runner = getattr(tool, "onayli_islev", None)
    if not callable(runner):
        raise OnayHatasi("Araç, iptal destekli onaylı yürütme sağlamıyor.")
    try:
        inspect.signature(runner).bind_partial(iptal_olayi=threading.Event())
    except (TypeError, ValueError) as exc:
        raise OnayHatasi("Araç yürütücüsü iptal sinyalini kabul etmiyor.") from exc
    return tool, runner


def _yurutucu_uygun(runner, args: dict[str, Any]) -> None:
    try:
        inspect.signature(runner).bind(**args, iptal_olayi=threading.Event())
    except (TypeError, ValueError) as exc:
        raise OnayHatasi("Araç parametreleri iptal destekli yürütücüyle uyumlu değil.") from exc


def _olay(event_type: str, approval: dict[str, Any], status: str, **more: Any) -> None:
    payload = {
        "approval_id": approval["id"], "tool_id": approval["tool_id"],
        "profile_id": approval["profile_id"], "status": status,
        "requester": approval["requester"], **more,
    }
    CORE.record_event(Event(
        event_id=uuid.uuid4().hex, event_type=event_type, source="agent_approval",
        occurred_at=_iso(_simdi()), severity="info", payload=payload,
    ))


def _yetki_reddi_kaydet(profile_id: str, tool_id: str) -> None:
    fake = {"id": uuid.uuid4().hex, "tool_id": tool_id, "profile_id": profile_id, "requester": "agent"}
    _olay("agent.approval.denied", fake, "denied")


def _profil_izinli(approval: dict[str, Any]) -> bool:
    try:
        profile = next((row for row in agent_profilleri.DEPO.listele()
                        if row["id"] == approval["profile_id"]), None)
        if profile is None or not profile["enabled"]:
            return False
        agent_izin.izinli_araclar(profile, (approval["tool_id"],))
        return True
    except (agent_izin.AgentIzinHatasi, agent_profilleri.AgentProfilHatasi):
        return False


def _expire_locked(now: datetime) -> None:
    for item in _ISLEMLER.values():
        if item["status"] == "pending" and item["expires_at"] <= now:
            _olay("agent.approval.finished", item, "expired")
            item["status"] = "expired"
            item["cancel_event"].set()


def istek_olustur(tool_id: str, args: dict[str, Any], *, profile_id: str, requester: str = "agent") -> dict[str, Any]:
    """Create a bounded proposal; it is not executable until locally approved."""
    if not isinstance(tool_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", tool_id):
        raise OnayHatasi("Araç kimliği geçersiz.")
    if not isinstance(profile_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", profile_id):
        raise OnayHatasi("Agent profili geçersiz.")
    if requester not in {"agent", "user"}:
        raise OnayHatasi("İstek kaynağı geçersiz.")
    if requester != "agent":
        raise OnayHatasi("Agent profiline bağlı olmayan işlem önerisi kabul edilmiyor.")
    if not isinstance(args, dict):
        raise OnayHatasi("İşlem parametreleri JSON nesnesi olmalı.")
    if "profile_id" in args and args["profile_id"] != profile_id:
        raise OnayHatasi("Agent yalnızca kendi profiline bağlı işlem önerebilir.")
    try:
        encoded = json.dumps(args, ensure_ascii=False, allow_nan=False, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise OnayHatasi("İşlem parametreleri JSON olarak saklanamıyor.") from exc
    if len(encoded) > MAX_ARGUMAN_KARAKTER:
        raise OnayHatasi("İşlem parametreleri çok uzun.")
    try:
        profile = next((row for row in agent_profilleri.DEPO.listele() if row["id"] == profile_id), None)
        if profile is None or not profile["enabled"]:
            raise agent_izin.AgentIzinHatasi("Agent profili etkin değil.")
        agent_izin.izinli_araclar(profile, (tool_id,))
    except (agent_izin.AgentIzinHatasi, agent_profilleri.AgentProfilHatasi):
        _yetki_reddi_kaydet(profile_id, tool_id)
        raise OnayHatasi("Bu agent profili bu aracı onay isteği olarak kullanamaz.") from None
    tool, runner = _arac_bul(tool_id)
    _sema_dogrula(args, tool.parametreler)
    _yurutucu_uygun(runner, args)
    now = _simdi()
    item = {
        "id": uuid.uuid4().hex, "tool_id": tool_id, "tool_name": tool.ad,
        "description": str(tool.aciklama)[:600], "source": str(tool.kaynak)[:80],
        "profile_id": profile_id, "requester": requester, "args": deepcopy(args),
        "schema": deepcopy(tool.parametreler), "runner": runner,
        "status": "pending", "created_at": now, "expires_at": now + timedelta(seconds=BEKLEME_SANIYE),
        "cancel_event": threading.Event(), "future": None,
    }
    with _KILIT:
        _expire_locked(now)
        if sum(x["status"] == "pending" for x in _ISLEMLER.values()) >= MAX_BEKLEYEN:
            raise OnayHatasi("Bekleyen işlem sınırına ulaşıldı.")
        terminal = [key for key, value in _ISLEMLER.items() if value["status"] not in {"pending", "running"}]
        for old_id in terminal[:-MAX_TARIHCE + 1]:
            _ISLEMLER.pop(old_id, None)
        _olay("agent.approval.pending", item, "pending")
        _ISLEMLER[item["id"]] = item
    return _gorunum(item)


def _gorunum(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": item["id"], "tool_id": item["tool_id"], "tool_name": item["tool_name"],
        "description": item["description"], "source": item["source"],
        "profile_id": item["profile_id"], "requester": item["requester"],
        "args": deepcopy(item["args"]), "status": item["status"],
        "created_at": _iso(item["created_at"]), "expires_at": _iso(item["expires_at"]),
        "cancel_requested": item["cancel_event"].is_set(),
    }


def listele() -> list[dict[str, Any]]:
    with _KILIT:
        _expire_locked(_simdi())
        return [_gorunum(item) for item in sorted(_ISLEMLER.values(), key=lambda x: x["created_at"], reverse=True)
                if item["status"] in {"pending", "running"}]


def bekleyen_sayisi() -> int:
    with _KILIT:
        _expire_locked(_simdi())
        return sum(item["status"] == "pending" for item in _ISLEMLER.values())


def karar_ver(approval_id: str, *, approve: bool) -> dict[str, Any]:
    """Approve once and execute the exact previewed arguments, or reject."""
    if not isinstance(approval_id, str) or not _ID.fullmatch(approval_id):
        raise OnayHatasi("İşlem kimliği geçersiz.")
    if not isinstance(approve, bool):
        raise OnayHatasi("Karar true/false olmalı.")
    with _KILIT:
        _expire_locked(_simdi())
        item = _ISLEMLER.get(approval_id)
        if item is None or item["status"] != "pending":
            raise OnayHatasi("İşlem beklemede değil; süresi dolmuş veya daha önce karara bağlanmış olabilir.")
        if not approve:
            _olay("agent.approval.finished", item, "rejected")
            item["status"] = "rejected"
            return {"id": approval_id, "status": "rejected"}
        if not _profil_izinli(item):
            _olay("agent.approval.denied", item, "denied")
            _olay("agent.approval.finished", item, "cancelled")
            item["status"] = "cancelled"
            item["cancel_event"].set()
            raise OnayHatasi("Agent profili kapandı veya izni değişti; öneri iptal edildi.")
        if sum(x["status"] == "running" for x in _ISLEMLER.values()) >= MAX_ESZAMANLI:
            raise OnayHatasi("Aynı anda en fazla iki onaylı işlem yürütülebilir.")
        tool, runner = _arac_bul(item["tool_id"])
        if (tool.kaynak != item["source"] or tool.parametreler != item["schema"]
                or tool.aciklama[:600] != item["description"] or runner is not item["runner"]):
            raise OnayHatasi("Araç tanımı değişti; yeni bir öneri oluşturun.")
        _sema_dogrula(item["args"], tool.parametreler)
        _yurutucu_uygun(runner, item["args"])
        _olay("agent.approval.approved", item, "approved")
        item["status"] = "running"
        future = _YURUTUCU.submit(runner, **deepcopy(item["args"]), iptal_olayi=item["cancel_event"])
        item["future"] = future
    started = time.monotonic()
    try:
        result = future.result(timeout=arac_kaydi.ARAC_SURESI)
        status = "completed"
        safe_result = str(result or "")[:arac_kaydi.CIKTI_SINIRI]
    except FutureTimeout:
        item["cancel_event"].set()
        status = "timed_out"
        safe_result = "Araç zaman sınırını aştı; iptal sinyali gönderildi."
    except AraçİptalEdildi:
        status = "cancelled"
        safe_result = "Araç iptal sinyalini uyguladı."
    except Exception as exc:  # result details are not persisted
        status = "failed"
        safe_result = f"Araç hatası: {type(exc).__name__}"
    with _KILIT:
        item["status"] = status
        item["future"] = None
        try:
            _olay("agent.approval.finished", item, status,
                  elapsed_ms=min(120_000, int((time.monotonic() - started) * 1000)))
        except Exception as exc:
            raise OnayDenetimHatasi(
                "Araç yürütmesi tamamlandı veya sonuçlandı; son denetim kaydı yazılamadı. Yeniden denemeyin."
            ) from exc
    return {"id": approval_id, "status": status, "result": safe_result}


def iptal_et(approval_id: str) -> dict[str, Any]:
    if not isinstance(approval_id, str) or not _ID.fullmatch(approval_id):
        raise OnayHatasi("İşlem kimliği geçersiz.")
    with _KILIT:
        item = _ISLEMLER.get(approval_id)
        if item is None or item["status"] not in {"pending", "running"}:
            raise OnayHatasi("İşlem iptal edilebilir durumda değil.")
        if item["status"] == "pending":
            _olay("agent.approval.cancel_requested", item, "cancelled")
            _olay("agent.approval.finished", item, "cancelled")
            item["status"] = "cancelled"
            item["cancel_event"].set()
        else:
            _olay("agent.approval.cancel_requested", item, "cancelled")
            item["cancel_event"].set()
        return {"id": approval_id, "status": item["status"], "cancel_requested": True}


def iptal_profil(profile_id: str) -> int:
    """Revoke proposals when their owning agent profile is removed."""
    if not isinstance(profile_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", profile_id):
        raise OnayHatasi("Agent profili geçersiz.")
    count = 0
    with _KILIT:
        owned = [item for item in _ISLEMLER.values()
                 if item["profile_id"] == profile_id and item["status"] in {"pending", "running"}]
        running = sum(item["status"] == "running" for item in owned)
        for item in owned:
            _olay("agent.approval.cancel_requested", item, "cancelled")
            if item["status"] == "pending":
                _olay("agent.approval.finished", item, "cancelled")
                item["status"] = "cancelled"
            item["cancel_event"].set()
            count += 1
    if running:
        raise OnayHatasi("Çalışan işlem için iptal istendi; bitince agent profilini yeniden silin.")
    return count


def sifirla_test_icin() -> None:
    """Clear process state for isolated tests only."""
    with _KILIT:
        _ISLEMLER.clear()
