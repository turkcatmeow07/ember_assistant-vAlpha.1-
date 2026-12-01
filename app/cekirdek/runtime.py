# -*- coding: utf-8 -*-
"""EMBER Core: WorldState, EventBus ve tur bağlamının ortak sahibi."""
from __future__ import annotations

import math
from pathlib import Path
from threading import RLock
from typing import Any

from .context import ContextBuilder, CoreContext
from .event_bus import Event, EventBus
from .world_state import StateFact, WorldState


class EmberCore:
    def __init__(self, *, event_history: int = 200) -> None:
        self.world_state = WorldState()
        self.event_bus = EventBus(history_limit=event_history)
        self.context_builder = ContextBuilder(self.world_state)
        self._turn_lock = RLock()
        self._active_turns: set[str] = set()
        self._telemetry_service = None
        self._event_store = None
        self._notification_center = None
        self._reminder_service = None
        self._subscriptions = [
            self.event_bus.subscribe("conversation.turn.started", self._turn_started),
            self.event_bus.subscribe("conversation.turn.finished", self._turn_finished),
            self.event_bus.subscribe("llm.provider.succeeded", self._provider_succeeded),
            self.event_bus.subscribe("llm.provider.failed", self._provider_failed),
        ]

    def set_fact(self, key: str, value: Any, **kwargs: Any) -> StateFact:
        """Bir adaptörün dünya durumunu yazması için olay üreten ortak giriş."""
        fact = self.world_state.set_fact(key, value, **kwargs)
        self.event_bus.publish(
            "world.fact.updated",
            source="world_state",
            payload={
                "key": fact.key,
                "source": fact.source,
                "observed_at": fact.observed_at,
                "trust": fact.trust,
                "sensitivity": fact.sensitivity,
                "prompt_visible": fact.prompt_visible,
            },
        )
        return fact

    def remove_fact(self, key: str) -> bool:
        removed = self.world_state.remove_fact(key)
        if removed:
            self.event_bus.publish(
                "world.fact.removed",
                source="world_state",
                payload={"key": key},
            )
        return removed

    def build_context(
        self,
        *,
        provider_class: str = "sohbet",
        behavior_profile: dict[str, Any] | None = None,
    ) -> CoreContext:
        return self.context_builder.build(
            provider_class=provider_class,
            behavior_profile=behavior_profile,
        )

    def start_turn(
        self,
        *,
        provider_class: str,
        behavior_profile: dict[str, Any] | None = None,
    ) -> CoreContext:
        context = self.build_context(provider_class=provider_class, behavior_profile=behavior_profile)
        self.event_bus.publish(
            "conversation.turn.started",
            source="router",
            correlation_id=context.turn_id,
            payload={
                "turn_id": context.turn_id,
                "provider_class": context.provider_class,
                "behavior_mode": (behavior_profile or {}).get("mod", "sohbet"),
            },
        )
        return context

    def finish_turn(
        self,
        context: CoreContext,
        *,
        status: str,
        output_chars: int = 0,
        error_code: int | None = None,
    ) -> Event:
        if status not in {"completed", "failed", "cancelled"}:
            raise ValueError("Geçersiz tur bitiş durumu.")
        return self.event_bus.publish(
            "conversation.turn.finished",
            source="router",
            correlation_id=context.turn_id,
            severity="error" if status == "failed" else "info",
            payload={
                "turn_id": context.turn_id,
                "status": status,
                "output_chars": max(0, int(output_chars)),
                "error_code": error_code,
            },
        )

    def provider_succeeded(self, *, provider: str, model: str, elapsed_ms: int) -> Event:
        return self.event_bus.publish(
            "llm.provider.succeeded",
            source="router",
            payload={
                "provider": str(provider)[:100],
                "model": str(model)[:160],
                "elapsed_ms": max(0, int(elapsed_ms)),
            },
        )

    def provider_failed(self, *, provider: str, model: str, error_code: int, elapsed_ms: int) -> Event:
        return self.event_bus.publish(
            "llm.provider.failed",
            source="router",
            severity="warning" if error_code in (0, 429) else "error",
            payload={
                "provider": str(provider)[:100],
                "model": str(model)[:160],
                "error_code": int(error_code),
                "elapsed_ms": max(0, int(elapsed_ms)),
            },
        )

    def start_notifications(self, *, db_path: str | Path | None = None) -> dict[str, Any]:
        """Bildirim kuyruğunu ve seçilmiş olayların güvenli geçmişini başlat."""
        with self._turn_lock:
            if db_path is None:
                db_path = Path(__file__).resolve().parents[1] / "data" / "ember_core.db"
            if self._notification_center is None:
                from .notification_center import NotificationCenter
                # Aynı SQLite dosyasında ayrı tablolar kullanılır; ham sohbet verisi yazılmaz.
                self.start_event_store(db_path=db_path)
                self._notification_center = NotificationCenter(self.event_bus, db_path)
            return self._notification_center.status()

    def start_event_store(self, *, db_path: str | Path | None = None) -> dict[str, Any]:
        """Gizlilik filtreli seçilmiş olay deposunu bildirimlerden bağımsız başlat."""
        with self._turn_lock:
            if db_path is None:
                db_path = Path(__file__).resolve().parents[1] / "data" / "ember_core.db"
            if self._event_store is None:
                from .event_store import EventStore
                self._event_store = EventStore(self.event_bus, db_path)
            return self._event_store.status()

    def start_reminders(
        self, *, db_path: str | Path | None = None, task_db_path: str | Path | None = None,
        interval_seconds: int = 30,
    ) -> dict[str, Any]:
        """Start the bounded local-only reminder dispatcher."""
        with self._turn_lock:
            if db_path is None:
                db_path = Path(__file__).resolve().parents[1] / "data" / "ember_core.db"
            if task_db_path is None:
                task_db_path = Path(__file__).resolve().parents[1] / "data" / "ember_asistan.db"
            self.start_notifications(db_path=db_path)
            if self._reminder_service is None:
                from ember_depo import EmberDepo
                from .reminder_service import ReminderService
                store = EmberDepo(task_db_path)
                center = self._notification_center
                if center is None:
                    raise RuntimeError("Bildirim merkezi başlatılamadı.")
                self._reminder_service = ReminderService(
                    store, center.deliver_reminder, interval_seconds=interval_seconds,
                )
            return self._reminder_service.start()

    def reminder_status(self) -> dict[str, Any]:
        with self._turn_lock:
            service = self._reminder_service
        return service.status() if service is not None else {"running": False, "delivered": 0}

    def stop_reminders(self) -> None:
        with self._turn_lock:
            service = self._reminder_service
            self._reminder_service = None
        if service is not None:
            service.stop()

    def record_event(self, event: Event) -> None:
        """Allowlist edilmiş olayı sakla; depolama hatasını çağırana bildir."""
        self.start_event_store()
        with self._turn_lock:
            store = self._event_store
        if store is None:
            raise RuntimeError("Olay deposu başlatılamadı.")
        store.record(event)

    def event_history(self, *, limit: int = 100, event_type: str | None = None) -> list[dict[str, Any]]:
        with self._turn_lock:
            store = self._event_store
        if store is None:
            return []
        return store.history(limit=limit, event_type=event_type)

    @property
    def event_store_active(self) -> bool:
        with self._turn_lock:
            return self._event_store is not None

    def notification_list(self, *, limit: int = 50) -> dict[str, Any]:
        with self._turn_lock:
            center = self._notification_center
        if center is None:
            return {"enabled": False, "settings": {}, "unread_count": 0,
                    "deferred_count": 0, "active_count": 0, "items": []}
        return center.list_notifications(limit=limit)

    def notification_status(self) -> dict[str, Any]:
        with self._turn_lock:
            center = self._notification_center
        return center.status() if center is not None else {"enabled": False, "unread_count": 0}

    def notification_mark_read(self, notification_id: int | None = None, *, all_unread: bool = False) -> int:
        with self._turn_lock:
            center = self._notification_center
        if center is None:
            raise RuntimeError("Bildirim merkezi başlatılmadı.")
        return center.mark_read(notification_id, all_unread=all_unread)

    def notification_dismiss(self, notification_id: int) -> bool:
        with self._turn_lock:
            center = self._notification_center
        if center is None:
            raise RuntimeError("Bildirim merkezi başlatılmadı.")
        return center.dismiss(notification_id)

    def notification_update_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        with self._turn_lock:
            center = self._notification_center
        if center is None:
            raise RuntimeError("Bildirim merkezi başlatılmadı.")
        return center.update_settings(updates)

    def start_telemetry(self, *, interval_seconds: int = 30, db_path: str | Path | None = None, adapter=None) -> dict[str, Any]:
        """Salt-okunur sensör hizmetini, olay geçmişini ve bildirim merkezini başlat."""
        with self._turn_lock:
            if self._telemetry_service is not None:
                return self._telemetry_service.status()
            if db_path is None:
                db_path = Path(__file__).resolve().parents[1] / "data" / "ember_core.db"
            self.start_notifications(db_path=db_path)
            from .telemetry_service import TelemetryService
            self._telemetry_service = TelemetryService(
                self, interval_seconds=interval_seconds, adapter=adapter,
            )
            return self._telemetry_service.start()

    def stop_telemetry(self) -> None:
        """Sensör worker'ını ve kalıcı olay/bildirim aboneliklerini kapat."""
        self.stop_reminders()
        with self._turn_lock:
            service = self._telemetry_service
            store = self._event_store
            center = self._notification_center
            self._telemetry_service = None
            self._event_store = None
            self._notification_center = None
        if service is not None:
            service.stop()
        if center is not None:
            center.close()
        if store is not None:
            store.close()

    def telemetry_status(self) -> dict[str, Any]:
        with self._turn_lock:
            service = self._telemetry_service
            store = self._event_store
            center = self._notification_center
        return {
            "service": service.status() if service is not None else {"status": "not_started", "running": False},
            "event_store": store.status() if store is not None else {"enabled": False, "event_count": 0},
            "notifications": center.status() if center is not None else {"enabled": False, "unread_count": 0},
        }

    def resource_capacity_status(self) -> dict[str, Any]:
        """Return a conservative child-parallelism budget from fresh local telemetry."""
        cpu_fact = self.world_state.get_fact("system.cpu")
        memory_fact = self.world_state.get_fact("system.memory")

        def metric(fact: StateFact | None, key: str) -> float | None:
            if (fact is None or fact.source != "windows_telemetry" or fact.trust != "trusted"
                    or fact.sensitivity != "public" or fact.confidence < 0.9
                    or not isinstance(fact.value, dict)):
                return None
            value = fact.value.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return None
            number = float(value)
            return number if math.isfinite(number) else None

        cpu_percent = metric(cpu_fact, "percent")
        memory_percent = metric(memory_fact, "percent")
        available_gb = metric(memory_fact, "available_gb")
        if (cpu_percent is None or memory_percent is None or available_gb is None
                or not 0.0 <= cpu_percent <= 100.0
                or not 0.0 <= memory_percent <= 100.0
                or available_gb < 0.0):
            return {
                "status": "unknown", "max_parallel_subagents": 1,
                "reason": "trusted_local_measurement_unavailable",
            }

        if cpu_percent >= 90.0:
            reason = "cpu_pressure"
        elif memory_percent >= 90.0 or available_gb <= 0.5:
            reason = "memory_pressure"
        else:
            return {
                "status": "normal", "max_parallel_subagents": 2,
                "reason": "within_measured_budget",
                "observed_at": min(cpu_fact.observed_at, memory_fact.observed_at),
            }
        return {
            "status": "constrained", "max_parallel_subagents": 1,
            "reason": reason,
            "observed_at": min(cpu_fact.observed_at, memory_fact.observed_at),
        }

    def status(self) -> dict[str, Any]:
        with self._turn_lock:
            active = sorted(self._active_turns)
        return {
            "world_state": {"fact_count": len(self.world_state.snapshot())},
            "event_bus": self.event_bus.status(),
            "active_turn_count": len(active),
            "active_turn_ids": active,
            "telemetry": self.telemetry_status(),
            "resource_capacity": self.resource_capacity_status(),
        }

    def _turn_started(self, event: Event) -> None:
        turn_id = str(event.payload.get("turn_id", ""))
        if not turn_id:
            return
        with self._turn_lock:
            self._active_turns.add(turn_id)
        self.world_state.set_fact(
            "assistant.activity",
            {"state": "thinking", "turn_id": turn_id},
            source="ember_core",
            trust="trusted",
            sensitivity="personal",
            prompt_visible=False,
        )

    def _turn_finished(self, event: Event) -> None:
        turn_id = str(event.payload.get("turn_id", ""))
        with self._turn_lock:
            self._active_turns.discard(turn_id)
            state = "thinking" if self._active_turns else "idle"
        self.world_state.set_fact(
            "assistant.activity",
            {"state": state, "last_turn_status": event.payload.get("status"),
             "last_output_chars": event.payload.get("output_chars", 0)},
            source="ember_core",
            trust="trusted",
            sensitivity="personal",
            prompt_visible=False,
        )

    def _provider_succeeded(self, event: Event) -> None:
        self.world_state.set_fact(
            "llm.last_call",
            {"status": "succeeded", "provider": event.payload.get("provider"),
             "model": event.payload.get("model"), "elapsed_ms": event.payload.get("elapsed_ms")},
            source="router",
            trust="trusted",
            sensitivity="personal",
            prompt_visible=False,
        )

    def _provider_failed(self, event: Event) -> None:
        self.world_state.set_fact(
            "llm.last_call",
            {"status": "failed", "provider": event.payload.get("provider"),
             "model": event.payload.get("model"), "error_code": event.payload.get("error_code"),
             "elapsed_ms": event.payload.get("elapsed_ms")},
            source="router",
            trust="trusted",
            sensitivity="personal",
            prompt_visible=False,
        )


CORE = EmberCore()
