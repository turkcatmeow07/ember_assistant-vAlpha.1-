# -*- coding: utf-8 -*-
"""Bounded local delivery loop for user-created reminders."""
from __future__ import annotations

from datetime import datetime, timezone
import logging
from threading import Event, Lock, Thread, current_thread
from typing import Any, Callable

_LOG = logging.getLogger(__name__)


class ReminderService:
    """Poll due reminders in bounded batches and deliver only to local notifications."""

    def __init__(
        self,
        store: Any,
        deliver: Callable[[int, str], bool],
        *,
        interval_seconds: int = 30,
        batch_size: int = 20,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, int) or not 5 <= interval_seconds <= 3600:
            raise ValueError("Hatırlatıcı tarama aralığı 5-3600 saniye olmalı.")
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or not 1 <= batch_size <= 50:
            raise ValueError("Hatırlatıcı parti sınırı 1-50 arasında olmalı.")
        self._store = store
        self._deliver = deliver
        self._interval = interval_seconds
        self._batch_size = batch_size
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._stop = Event()
        self._lock = Lock()
        self._thread: Thread | None = None
        self._delivered = 0
        self._last_error: str | None = None

    def tick(self) -> int:
        """Process one bounded batch; failures leave reminders pending for a later tick."""
        count = 0
        now = self._clock()
        with self._lock:
            rows = self._store.bekleyen_hatirlaticilar(simdi=now, limit=self._batch_size)
            for row in rows:
                reminder_id = row.get("id")
                title = row.get("baslik")
                try:
                    if not self._deliver(reminder_id, title):
                        # Do not walk an unbounded backlog while delivery is disabled.
                        break
                    self._store.hatirlatici_durumunu_guncelle(reminder_id, "gonderildi")
                except Exception as exc:
                    self._last_error = type(exc).__name__
                    _LOG.warning("Yerel hatırlatıcı teslimi başarısız (%s)", type(exc).__name__)
                    continue
                count += 1
                self._delivered += 1
                self._last_error = None
        return count

    def start(self) -> dict[str, Any]:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._stop.clear()
                self._thread = Thread(target=self._run, name="ember-reminders", daemon=True)
                self._thread.start()
        return self.status()

    def _run(self) -> None:
        while not self._stop.is_set():
            self.tick()
            self._stop.wait(self._interval)

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not current_thread():
            thread.join(timeout=min(5, self._interval + 1))
        with self._lock:
            if thread is self._thread and (thread is None or not thread.is_alive()):
                self._thread = None

    def status(self) -> dict[str, Any]:
        thread = self._thread
        return {"running": bool(thread and thread.is_alive()), "interval_seconds": self._interval,
                "batch_size": self._batch_size, "delivered": self._delivered, "last_error": self._last_error}
