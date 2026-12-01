# -*- coding: utf-8 -*-
"""Agent çalıştırmalarının içerik tutmayan, sınırlı yerel etkinlik kaydı."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from datetime import datetime, timezone
import threading
import uuid

from cekirdek.runtime import CORE

_KILIT = threading.RLock()
_KAYITLAR: deque[dict] = deque(maxlen=200)
_AKTIF: dict[str, dict] = {}


def baslat(profile_id: str, task_chars: int, *, parent_run_id: str = "", depth: int = 0) -> str:
    event_id = uuid.uuid4().hex
    row = {
        "event_id": event_id,
        "time": datetime.now(timezone.utc).isoformat(),
        "profile_id": str(profile_id or "")[:40],
        "parent_run_id": str(parent_run_id or "")[:32],
        "depth": max(0, min(int(depth or 0), 2)),
        "task_chars": max(0, min(int(task_chars or 0), 8000)),
        "status": "running",
        "tool_access": "none",
        "tools_used": 0,
    }
    event = CORE.event_bus.publish(
        "agent.run.started", source="agent_runtime",
        payload={"run_id": event_id, "parent_run_id": row["parent_run_id"],
                 "depth": row["depth"], "profile_id": row["profile_id"],
                 "task_chars": row["task_chars"], "status": "running",
                 "tool_access": "none", "tools_used": 0},
    )
    # Denetim kaydı yazılamazsa model çağrısı başlatılmaz.
    CORE.record_event(event)
    with _KILIT:
        _KAYITLAR.append(row)
        _AKTIF[event_id] = row
    return event_id


def baglam(event_id: str, *, memory_scope: str, model_policy: str) -> None:
    with _KILIT:
        row = next((item for item in reversed(_KAYITLAR) if item["event_id"] == event_id), None)
        if row is not None:
            row["memory_scope"] = str(memory_scope or "none")[:20]
            row["model_policy"] = str(model_policy or "inherit")[:20]


def bitir(event_id: str, *, status: str, elapsed_ms: int, error_status: int | None = None,
          provider: str = "", model: str = "") -> None:
    if status not in {"completed", "failed", "cancelled", "timed_out"}:
        status = "failed"
    with _KILIT:
        row = _AKTIF.get(event_id)
        if row is None:
            return
        payload = {
            "run_id": event_id, "profile_id": row["profile_id"],
            "parent_run_id": row.get("parent_run_id", ""), "depth": row.get("depth", 0),
            "task_chars": row["task_chars"], "status": status,
            "tool_access": "none", "tools_used": 0,
            "elapsed_ms": max(0, min(int(elapsed_ms or 0), 120_000)),
        }
        if "memory_scope" in row:
            payload["memory_scope"] = row["memory_scope"]
        if "model_policy" in row:
            payload["model_policy"] = row["model_policy"]
        if error_status is not None:
            payload["error_status"] = max(400, min(int(error_status), 599))
        if provider:
            payload["provider"] = str(provider)[:80]
        if model:
            payload["model"] = str(model)[:120]
    event = CORE.event_bus.publish("agent.run.finished", source="agent_runtime", payload=payload)
    CORE.record_event(event)
    with _KILIT:
        row = _AKTIF.pop(event_id, None)
        if row is None:
            return
        row.update({
            "status": status,
            "elapsed_ms": max(0, min(int(elapsed_ms or 0), 120_000)),
            "provider": str(provider or "")[:80],
            "model": str(model or "")[:120],
        })
        if error_status is not None:
            row["error_status"] = max(400, min(int(error_status), 599))


def listele(adet: int = 50) -> list[dict]:
    adet = max(1, min(int(adet), 200))
    if CORE.event_store_active:
        starts = CORE.event_history(limit=200, event_type="agent.run.started")
        finishes = CORE.event_history(limit=200, event_type="agent.run.finished")
        rows: dict[str, dict] = {}
        for event in starts:
            payload = event["payload"]
            run_id = payload.get("run_id")
            if not run_id:
                continue
            rows[run_id] = {
                "event_id": run_id, "time": event["occurred_at"],
                "parent_run_id": payload.get("parent_run_id", ""),
                "depth": payload.get("depth", 0),
                "profile_id": payload.get("profile_id", ""),
                "task_chars": payload.get("task_chars", 0),
                "status": "running", "tool_access": "none", "tools_used": 0,
            }
        for event in finishes:
            payload = event["payload"]
            run_id = payload.get("run_id")
            if not run_id:
                continue
            row = rows.setdefault(run_id, {
                "event_id": run_id, "time": event["occurred_at"],
                "parent_run_id": payload.get("parent_run_id", ""),
                "depth": payload.get("depth", 0),
                "profile_id": payload.get("profile_id", ""),
                "task_chars": payload.get("task_chars", 0),
                "tool_access": "none", "tools_used": 0,
            })
            row.update({key: payload[key] for key in (
                "profile_id", "parent_run_id", "depth", "task_chars", "status", "memory_scope", "model_policy",
                "tool_access", "tools_used", "elapsed_ms", "error_status", "provider", "model",
            ) if key in payload})
            row["time"] = event["occurred_at"]
        return sorted(rows.values(), key=lambda item: item["time"], reverse=True)[:adet]
    with _KILIT:
        return deepcopy(list(_KAYITLAR)[-adet:][::-1])


def temizle() -> None:
    """Test ve yerel bakım için kayıtları bellekten siler."""
    with _KILIT:
        _KAYITLAR.clear()
        _AKTIF.clear()
