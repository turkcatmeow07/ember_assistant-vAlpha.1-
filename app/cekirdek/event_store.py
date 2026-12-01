# -*- coding: utf-8 -*-
"""Seçilmiş sistem olayları için sınırlı ve gizlilik filtreli SQLite deposu."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sqlite3
from threading import RLock
from typing import Any, Iterator

from .event_bus import Event, EventBus

_ALLOWED_EVENTS = {
    "system.alert.raised", "system.alert.escalated", "system.alert.cleared",
    "system.sensor.failed", "system.telemetry.unsupported",
        "agent.run.started", "agent.run.finished", "agent.delegation.denied", "agent.delegation.throttled",
    "agent.approval.pending", "agent.approval.denied", "agent.approval.approved", "agent.approval.cancel_requested",
    "agent.approval.finished",
    "privacy.transmission.pending", "privacy.transmission.approved", "privacy.transmission.rejected",
    "privacy.transmission.finished",
}
_ALLOWED_PAYLOAD = {
    "alert_key", "metric", "value", "threshold", "unit", "level",
    "previous_level", "sensor", "error_type", "platform", "reason",
    "run_id", "parent_run_id", "profile_id", "task_chars", "task_count", "depth", "denial_reason", "status", "memory_scope",
    "requested_parallelism", "effective_parallelism", "resource_status",
    "model_policy", "tool_access", "tools_used", "elapsed_ms", "error_status",
    "provider", "model",
    "approval_id", "tool_id", "requester", "preview_chars", "data_kind", "cost_class",
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EventStore:
    """Ham sohbeti, LLM cevabını veya kişisel yolları saklamayan olay deposu."""

    def __init__(
        self,
        event_bus: EventBus,
        db_path: str | Path,
        *,
        retention_days: int = 30,
        max_events: int = 1000,
    ) -> None:
        if not 1 <= int(retention_days) <= 365:
            raise ValueError("retention_days 1-365 arasında olmalı.")
        if not 10 <= int(max_events) <= 10000:
            raise ValueError("max_events 10-10000 arasında olmalı.")
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.retention_days = int(retention_days)
        self.max_events = int(max_events)
        self._lock = RLock()
        self._bus = event_bus
        self._tokens: list[int] = []
        self._init_db()
        self._tokens = [
            event_bus.subscribe("system.alert.*", self._on_event),
            event_bus.subscribe("system.sensor.*", self._on_event),
            event_bus.subscribe("system.telemetry.unsupported", self._on_event),
        ]

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=10000")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(
                """CREATE TABLE IF NOT EXISTS core_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    source TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )"""
            )
            db.execute("CREATE INDEX IF NOT EXISTS idx_core_events_time ON core_events(occurred_at DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_core_events_type ON core_events(event_type, occurred_at DESC)")

    @staticmethod
    def _safe_payload(payload: dict[str, Any]) -> dict[str, Any]:
        safe: dict[str, Any] = {}
        allowed_enums = {
            "alert_key": {"cpu_high", "memory_high", "disk_low", "battery_low"},
            "metric": {"cpu.percent", "memory.percent", "disk.free", "battery.percent"},
            "unit": {"percent", "GB"},
            "level": {"warning", "critical"},
            "previous_level": {"warning", "critical"},
            "sensor": {"cpu", "memory", "disk", "battery", "all", "telemetry_service"},
            "platform": {"win32", "linux", "darwin"},
            "reason": {"platform_not_windows"},
            "status": {"running", "pending", "denied", "approved", "completed", "failed", "cancelled", "rejected", "expired", "timed_out"},
            "memory_scope": {"none", "shared", "agent"},
            "data_kind": {"personal", "sensitive"},
            "cost_class": {"free", "paid", "unknown"},
            "model_policy": {"inherit", "free_first", "free_only"},
            "tool_access": {"none"},
            "resource_status": {"normal", "unknown", "constrained"},
            "denial_reason": {"depth_limit", "budget_limit", "token_limit", "invalid_profile", "invalid_request", "timeout", "cancelled", "quota_unknown", "resource_pressure", "hakem_direct", "hakem_error"},
        }
        numeric_fields = {"value", "threshold"}
        bounded_ints = {
            "task_chars": (0, 8000), "task_count": (0, 3), "depth": (0, 2), "elapsed_ms": (0, 120_000),
            "preview_chars": (0, 32_000),
            "error_status": (400, 599), "tools_used": (0, 20),
            "requested_parallelism": (1, 3), "effective_parallelism": (1, 2),
        }
        safe_label = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/ +@-]{0,79}$")
        secret_marker = re.compile(r"(?i)(api[_ -]?key|secret|token|bearer|sk-[A-Za-z0-9]{8,}|AIza[A-Za-z0-9_-]{15,})")
        for key, value in payload.items():
            if key not in _ALLOWED_PAYLOAD:
                continue
            if key in {"run_id", "parent_run_id", "profile_id", "approval_id", "tool_id"}:
                pattern = (r"^[a-f0-9]{32}$" if key in {"run_id", "parent_run_id", "approval_id"}
                           else r"^[a-z0-9][a-z0-9_-]{0,39}$" if key == "profile_id"
                           else r"^[A-Za-z0-9_-]{1,64}$")
                if isinstance(value, str) and re.fullmatch(pattern, value):
                    safe[key] = value
            elif key == "requester":
                if value in {"agent", "user"}:
                    safe[key] = value
            elif key in bounded_ints:
                minimum, maximum = bounded_ints[key]
                if isinstance(value, int) and not isinstance(value, bool) and minimum <= value <= maximum:
                    safe[key] = value
            elif key in {"provider", "model"}:
                if isinstance(value, str):
                    label = value.strip()
                    if safe_label.fullmatch(label) and not secret_marker.search(label):
                        safe[key] = label
            elif key in numeric_fields:
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    safe[key] = value
            elif key in allowed_enums:
                if isinstance(value, str) and value in allowed_enums[key]:
                    safe[key] = value
            elif key == "error_type":
                if isinstance(value, str) and value.isascii() and value.isalnum() and len(value) <= 60:
                    safe[key] = value
        encoded = json.dumps(safe, ensure_ascii=False, allow_nan=False)
        if len(encoded) > 1200:
            raise ValueError("Saklanan olay üst verisi sınırı aşıyor.")
        return safe

    def _on_event(self, event: Event) -> None:
        if event.event_type not in _ALLOWED_EVENTS:
            return
        self.record(event)

    def record(self, event: Event) -> None:
        """Allowlist içindeki olayı doğrudan ve hata görünür biçimde kalıcılaştır."""
        if event.event_type not in _ALLOWED_EVENTS:
            raise ValueError("Bu olay türü kalıcı depoda tutulmuyor.")
        payload = self._safe_payload(event.payload)
        with self._lock, self._connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO core_events(event_id,event_type,source,occurred_at,severity,payload_json) "
                "VALUES(?,?,?,?,?,?)",
                (event.event_id, event.event_type, event.source, event.occurred_at,
                 event.severity, json.dumps(payload, ensure_ascii=False, allow_nan=False)),
            )
            cutoff = (_utc_now() - timedelta(days=self.retention_days)).isoformat(timespec="seconds").replace("+00:00", "Z")
            db.execute("DELETE FROM core_events WHERE occurred_at < ?", (cutoff,))
            db.execute(
                "DELETE FROM core_events WHERE id NOT IN "
                "(SELECT id FROM core_events ORDER BY id DESC LIMIT ?)",
                (self.max_events,),
            )
        return None

    def history(self, *, limit: int = 100, event_type: str | None = None) -> list[dict[str, Any]]:
        if not 1 <= int(limit) <= 500:
            raise ValueError("limit 1-500 arasında olmalı.")
        query = "SELECT event_id,event_type,source,occurred_at,severity,payload_json FROM core_events"
        params: list[Any] = []
        if event_type is not None:
            if event_type not in _ALLOWED_EVENTS:
                raise ValueError("Bu olay türü kalıcı depoda tutulmuyor.")
            query += " WHERE event_type=?"
            params.append(event_type)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(int(limit))
        with self._lock, self._connect() as db:
            rows = db.execute(query, params).fetchall()
        return [{
            "event_id": row["event_id"], "event_type": row["event_type"],
            "source": row["source"], "occurred_at": row["occurred_at"],
            "severity": row["severity"], "payload": json.loads(row["payload_json"]),
        } for row in rows]

    def status(self) -> dict[str, Any]:
        with self._connect() as db:
            count = int(db.execute("SELECT COUNT(*) FROM core_events").fetchone()[0])
        return {"enabled": True, "event_count": count, "retention_days": self.retention_days,
                "max_events": self.max_events, "database": self.db_path.name}

    def close(self) -> None:
        tokens, self._tokens = self._tokens, []
        for token in tokens:
            self._bus.unsubscribe(token)
