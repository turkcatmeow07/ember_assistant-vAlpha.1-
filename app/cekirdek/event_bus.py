# -*- coding: utf-8 -*-
"""EMBER için hafif, süreç içi olay omurgası.

İlk sürüm senkron ve bounded-history çalışır. Handler'lar kısa sürmeli;
uzun görevleri doğrudan burada çalıştırmak yerine görev kuyruğuna devretmelidir.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import logging
import re
from threading import RLock
from typing import Any, Callable
import uuid

_LOG = logging.getLogger(__name__)
_OLAY_TIPI = re.compile(r"^[a-zA-Z0-9_.-]{1,120}$")
_ONEM = {"debug", "info", "notice", "warning", "error", "critical"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _payload_kopyasi(payload: dict[str, Any] | None) -> dict[str, Any]:
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise TypeError("Olay payload alanı sözlük olmalı.")
    try:
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("Olay payload alanı yalnızca sonlu JSON verisi içerebilir.") from exc
    if len(encoded) > 12000:
        raise ValueError("Olay payload sınırı 12000 karakter.")
    return json.loads(encoded)


@dataclass(frozen=True)
class Event:
    event_id: str
    event_type: str
    source: str
    occurred_at: str
    severity: str = "info"
    correlation_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return deepcopy(asdict(self))


EventHandler = Callable[[Event], None]


def _event_kopyasi(event: Event) -> Event:
    return Event(
        event_id=event.event_id,
        event_type=event.event_type,
        source=event.source,
        occurred_at=event.occurred_at,
        severity=event.severity,
        correlation_id=event.correlation_id,
        payload=deepcopy(event.payload),
    )


class EventBus:
    """Tam eşleşmeli abonelik, wildcard aboneliği ve sınırlı olay geçmişi."""

    def __init__(self, history_limit: int = 200) -> None:
        if history_limit < 1:
            raise ValueError("history_limit en az 1 olmalı.")
        self._history: deque[Event] = deque(maxlen=history_limit)
        self._handlers: dict[int, tuple[str, EventHandler]] = {}
        self._next_token = 1
        self._lock = RLock()
        self._handler_errors = 0

    def subscribe(self, event_type: str, handler: EventHandler) -> int:
        gecisli = isinstance(event_type, str) and event_type.endswith(".*")
        kok = event_type[:-2] if gecisli else event_type
        if event_type != "*" and (not isinstance(kok, str) or not _OLAY_TIPI.fullmatch(kok)):
            raise ValueError("Geçersiz olay tipi.")
        if not callable(handler):
            raise TypeError("Olay handler'ı çağrılabilir olmalı.")
        with self._lock:
            token = self._next_token
            self._next_token += 1
            self._handlers[token] = (event_type, handler)
            return token

    def unsubscribe(self, token: int) -> bool:
        with self._lock:
            return self._handlers.pop(token, None) is not None

    def publish(
        self,
        event_type: str,
        *,
        source: str,
        payload: dict[str, Any] | None = None,
        severity: str = "info",
        correlation_id: str | None = None,
    ) -> Event:
        if not isinstance(event_type, str) or not _OLAY_TIPI.fullmatch(event_type):
            raise ValueError("Geçersiz olay tipi.")
        if not isinstance(source, str) or not source.strip() or len(source) > 100:
            raise ValueError("Olay kaynağı belirtilmeli ve 100 karakteri aşmamalı.")
        if severity not in _ONEM:
            raise ValueError("Geçersiz olay önem seviyesi.")
        if correlation_id is not None and (not isinstance(correlation_id, str) or len(correlation_id) > 100):
            raise ValueError("correlation_id en fazla 100 karakterlik metin olmalı.")
        event = Event(
            event_id=uuid.uuid4().hex,
            event_type=event_type,
            source=source.strip(),
            occurred_at=_now_iso(),
            severity=severity,
            correlation_id=correlation_id,
            payload=_payload_kopyasi(payload),
        )
        with self._lock:
            self._history.append(event)
            handlers = []
            for tip, handler in self._handlers.values():
                eslesir = tip == "*" or tip == event_type
                if tip.endswith(".*") and event_type.startswith(tip[:-1]):
                    eslesir = True
                if eslesir:
                    handlers.append(handler)
        # Kullanıcı kodunu kilit dışında çağır: handler yeniden abone olabilir veya olay yayınlayabilir.
        for handler in handlers:
            try:
                handler(_event_kopyasi(event))
            except Exception:  # noqa: BLE001 - tek handler tüm olay hattını düşürmesin
                with self._lock:
                    self._handler_errors += 1
                _LOG.exception("EMBER olay handler'ı başarısız: %s", event_type)
        return _event_kopyasi(event)

    def history(self, *, event_type: str | None = None, limit: int = 50) -> list[Event]:
        if limit < 0:
            raise ValueError("limit negatif olamaz.")
        with self._lock:
            events = list(self._history)
        if event_type:
            events = [event for event in events if event.event_type == event_type]
        return [_event_kopyasi(event) for event in (events[-limit:] if limit else [])]

    def status(self) -> dict[str, int]:
        with self._lock:
            return {
                "history_size": len(self._history),
                "history_limit": self._history.maxlen or 0,
                "subscriber_count": len(self._handlers),
                "handler_errors": self._handler_errors,
            }
