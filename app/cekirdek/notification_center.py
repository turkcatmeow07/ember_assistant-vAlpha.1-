# -*- coding: utf-8 -*-
"""EMBER için kalıcı, tekilleştirilmiş ve kullanıcı tercihli bildirim merkezi."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from threading import RLock
from typing import Any, Callable, Iterator

from .event_bus import Event, EventBus
from .notification_policy import NotificationPolicy, NotificationPolicyError


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class NotificationCenter:
    """EventBus olaylarını güvenli bildirimlere dönüştürür ve SQLite'ta tutar."""

    def __init__(
        self,
        event_bus: EventBus,
        db_path: str | Path,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._bus = event_bus
        self._clock = clock or _utc_now
        self._lock = RLock()
        self._init_db()
        self._tokens = [
            event_bus.subscribe("system.alert.*", self._on_event),
            event_bus.subscribe("system.sensor.failed", self._on_event),
            event_bus.subscribe("system.telemetry.unsupported", self._on_event),
            event_bus.subscribe("task.reminder.due", self._on_event),
        ]

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime):
            raise TypeError("NotificationCenter clock datetime döndürmeli.")
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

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
                """CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    dedupe_key TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'unread',
                    occurrences INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    available_at TEXT NOT NULL,
                    read_at TEXT,
                    dismissed_at TEXT,
                    resolved_at TEXT
                )"""
            )
            db.execute("CREATE INDEX IF NOT EXISTS idx_notifications_created ON notifications(created_at DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_notifications_dedupe ON notifications(dedupe_key, status)")
            db.execute(
                """CREATE TABLE IF NOT EXISTS notification_settings (
                    setting_key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )"""
            )
            row = db.execute(
                "SELECT value_json FROM notification_settings WHERE setting_key='policy'"
            ).fetchone()
            if row is None:
                settings = NotificationPolicy.DEFAULTS
                db.execute(
                    "INSERT INTO notification_settings(setting_key,value_json,updated_at) VALUES('policy',?,?)",
                    (json.dumps(settings, ensure_ascii=False), _iso(self._now())),
                )

    def settings(self) -> dict[str, Any]:
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT value_json FROM notification_settings WHERE setting_key='policy'"
            ).fetchone()
        raw = json.loads(row[0]) if row else {}
        return NotificationPolicy.normalize_settings(NotificationPolicy.DEFAULTS, raw)

    def update_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT value_json FROM notification_settings WHERE setting_key='policy'"
            ).fetchone()
            current = json.loads(row[0]) if row else NotificationPolicy.DEFAULTS.copy()
            new_settings = NotificationPolicy.normalize_settings(current, updates)
            db.execute(
                "INSERT INTO notification_settings(setting_key,value_json,updated_at) VALUES('policy',?,?) "
                "ON CONFLICT(setting_key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at",
                (json.dumps(new_settings, ensure_ascii=False), _iso(self._now())),
            )
            db.execute(
                "DELETE FROM notifications WHERE id NOT IN "
                "(SELECT id FROM notifications ORDER BY id DESC LIMIT ?)",
                (new_settings["max_items"],),
            )
        return new_settings

    def _available_at(self, event: Event, settings: dict[str, Any], now: datetime) -> str:
        # Kritik olaylar sessiz saatleri aşar; diğerleri sessiz saat bitene kadar kuyrukta bekler.
        quiet_until = None if NotificationPolicy.is_critical(event) else NotificationPolicy.quiet_until(now, settings)
        return _iso(quiet_until or now)

    def _on_event(self, event: Event) -> None:
        now = self._now()
        now_iso = _iso(now)
        settings = self.settings()
        alert_key = event.payload.get("alert_key") if isinstance(event.payload, dict) else None
        # Temizlenme olayı bildirim üretmese bile açık kaydı kapatmalıdır.
        if event.event_type == "system.alert.cleared" and isinstance(alert_key, str):
            self._handle_recovery(event, alert_key, settings, now_iso)
            return
        draft = NotificationPolicy.from_event(event)
        if draft is None or not settings["enabled"]:
            return
        severity = "critical" if NotificationPolicy.is_critical(event) else (
            event.severity if event.severity in {"warning", "error"} else "info"
        )
        if event.event_type in {"system.alert.raised", "system.alert.escalated"} and isinstance(alert_key, str):
            self._handle_alert(event, draft, alert_key, severity, settings, now, now_iso)
        elif event.event_type == "task.reminder.due":
            reminder_id = event.payload.get("reminder_id")
            if isinstance(reminder_id, int) and not isinstance(reminder_id, bool):
                self._handle_reminder(event, draft, reminder_id, severity, settings, now)
        else:
            sensor = event.payload.get("sensor", "unsupported") if isinstance(event.payload, dict) else "unsupported"
            cooldown = timedelta(minutes=settings["sensor_cooldown_minutes"])
            self._handle_repeated(event, draft, f"sensor:{sensor}:{event.event_type}", severity,
                                  settings, now, now_iso, cooldown)

    def _handle_reminder(
        self, event: Event, draft: dict[str, str], reminder_id: int, severity: str,
        settings: dict[str, Any], now: datetime,
    ) -> None:
        """Aynı yerel hatırlatıcı yeniden işlenirse ikinci bildirim oluşturma."""
        dedupe_key = f"reminder:{reminder_id}"
        with self._lock, self._connect() as db:
            exists = db.execute("SELECT 1 FROM notifications WHERE dedupe_key=? LIMIT 1", (dedupe_key,)).fetchone()
            if exists:
                return
            self._insert(db, event, draft, dedupe_key, severity, settings, now)

    def deliver_reminder(self, reminder_id: int, title: str) -> bool:
        """Yerel ve tekilleştirilmiş hatırlatıcı bildirimi oluştur; dış kanala göndermez."""
        if isinstance(reminder_id, bool) or not isinstance(reminder_id, int) or reminder_id < 1:
            raise ValueError("Hatırlatıcı kimliği pozitif tam sayı olmalı.")
        if not isinstance(title, str) or not title.strip() or len(title) > 240:
            raise ValueError("Hatırlatıcı başlığı 1-240 karakter olmalı.")
        if not self.settings()["enabled"]:
            return False  # Tercihe uy; hatırlatıcı beklemede kalıp yeniden açılınca denenir.
        event = self._bus.publish(
            "task.reminder.due", source="reminder_service",
            payload={"reminder_id": reminder_id, "reminder_title": title[:240]},
        )
        with self._lock, self._connect() as db:
            row = db.execute("SELECT 1 FROM notifications WHERE event_id=?", (event.event_id,)).fetchone()
            # EventBus handler hatası olsa da görev tamamlandı sayılmasın.
            if row is None:
                prior = db.execute("SELECT 1 FROM notifications WHERE dedupe_key=?", (f"reminder:{reminder_id}",)).fetchone()
                return prior is not None
        return True

    def _insert(
        self, db: sqlite3.Connection, event: Event, draft: dict[str, str], dedupe_key: str,
        severity: str, settings: dict[str, Any], now: datetime, *, status: str = "unread",
        force_now: bool = False,
    ) -> None:
        available = _iso(now) if force_now else self._available_at(event, settings, now)
        db.execute(
            """INSERT OR IGNORE INTO notifications(
                event_id,dedupe_key,event_type,title,message,category,severity,status,occurrences,
                created_at,updated_at,last_seen_at,available_at
            ) VALUES(?,?,?,?,?,?,?,?,1,?,?,?,?)""",
            (event.event_id, dedupe_key, event.event_type, draft["title"], draft["message"],
             draft["category"], severity, status, _iso(now), _iso(now), _iso(now), available),
        )
        db.execute(
            "DELETE FROM notifications WHERE id NOT IN (SELECT id FROM notifications ORDER BY id DESC LIMIT ?)",
            (settings["max_items"],),
        )

    def _handle_alert(
        self, event: Event, draft: dict[str, str], alert_key: str, severity: str,
        settings: dict[str, Any], now: datetime, now_iso: str,
    ) -> None:
        dedupe_key = f"alert:{alert_key}"
        escalated = event.event_type == "system.alert.escalated"
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT id,status,occurrences,read_at FROM notifications WHERE dedupe_key=? "
                "AND status IN ('unread','read') ORDER BY id DESC LIMIT 1", (dedupe_key,),
            ).fetchone()
            if row is None:
                self._insert(db, event, draft, dedupe_key, severity, settings, now, force_now=escalated)
                return
            new_status = "unread" if escalated else row["status"]
            available = _iso(now) if escalated else self._available_at(event, settings, now)
            db.execute(
                "UPDATE notifications SET event_id=?,event_type=?,title=?,message=?,severity=?,status=?,"
                "read_at=?,occurrences=occurrences+1,updated_at=?,last_seen_at=?,available_at=? WHERE id=?",
                (event.event_id, event.event_type, draft["title"], draft["message"], severity,
                 new_status, None if escalated else row["read_at"], now_iso, now_iso, available, row["id"]),
            )

    def _handle_recovery(self, event: Event, alert_key: str, settings: dict[str, Any], now_iso: str) -> None:
        dedupe_key = f"alert:{alert_key}"
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT id,status,title FROM notifications WHERE dedupe_key=? "
                "AND status IN ('unread','read') ORDER BY id DESC LIMIT 1", (dedupe_key,),
            ).fetchone()
            if row is not None:
                db.execute(
                    "UPDATE notifications SET status='resolved',resolved_at=?,updated_at=?,last_seen_at=? WHERE id=?",
                    (now_iso, now_iso, now_iso, row["id"]),
                )
            if settings["enabled"] and settings["notify_recovery"] and row is not None:
                title = f"Çözüldü: {row['title'].lower()}"
                recovery = {"title": title, "message": "Önceden bildirilen sistem uyarısı normale döndü.",
                            "category": "system_recovery"}
                self._insert(db, event, recovery, f"recovery:{alert_key}:{event.event_id}", "info",
                             settings, self._now(), status="unread")

    def _handle_repeated(
        self, event: Event, draft: dict[str, str], dedupe_key: str, severity: str,
        settings: dict[str, Any], now: datetime, now_iso: str, cooldown: timedelta,
    ) -> None:
        cutoff = _iso(now - cooldown)
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT id,occurrences FROM notifications WHERE dedupe_key=? AND created_at>=? "
                "ORDER BY id DESC LIMIT 1", (dedupe_key, cutoff),
            ).fetchone()
            if row is not None:
                db.execute(
                    "UPDATE notifications SET occurrences=occurrences+1,updated_at=?,last_seen_at=? WHERE id=?",
                    (now_iso, now_iso, row["id"]),
                )
                return
            self._insert(db, event, draft, dedupe_key, severity, settings, now)

    def list_notifications(self, *, limit: int = 50) -> dict[str, Any]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("Bildirim listesi sınırı 1-200 arasında olmalı.")
        now = self._now()
        now_iso = _iso(now)
        with self._lock, self._connect() as db:
            rows = db.execute(
                "SELECT id,event_type,title,message,category,severity,status,occurrences,created_at,"
                "updated_at,last_seen_at,available_at,read_at,dismissed_at,resolved_at "
                "FROM notifications ORDER BY id DESC LIMIT ?", (limit,),
            ).fetchall()
            counts = db.execute(
                "SELECT SUM(CASE WHEN status='unread' AND available_at<=? THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN status='unread' AND available_at>? THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN status IN ('unread','read') THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN status='unread' THEN 1 ELSE 0 END) FROM notifications",
                (now_iso, now_iso),
            ).fetchone()
        items = []
        for row in rows:
            item = dict(row)
            item["deferred"] = item["status"] == "unread" and item["available_at"] > now_iso
            items.append(item)
        return {
            "enabled": True,
            "settings": self.settings(),
            "unread_count": int(counts[0] or 0),
            "deferred_count": int(counts[1] or 0),
            "active_count": int(counts[2] or 0),
            "pending_unread_count": int(counts[3] or 0),
            "items": items,
        }

    def mark_read(self, notification_id: int | None = None, *, all_unread: bool = False) -> int:
        now_iso = _iso(self._now())
        with self._lock, self._connect() as db:
            if all_unread:
                cursor = db.execute(
                    "UPDATE notifications SET status='read',read_at=?,updated_at=? WHERE status='unread'",
                    (now_iso, now_iso),
                )
            else:
                if isinstance(notification_id, bool) or not isinstance(notification_id, int) or notification_id < 1:
                    raise ValueError("Geçerli bir bildirim numarası gerekli.")
                cursor = db.execute(
                    "UPDATE notifications SET status='read',read_at=?,updated_at=? WHERE id=? AND status='unread'",
                    (now_iso, now_iso, notification_id),
                )
            return cursor.rowcount

    def dismiss(self, notification_id: int) -> bool:
        if isinstance(notification_id, bool) or not isinstance(notification_id, int) or notification_id < 1:
            raise ValueError("Geçerli bir bildirim numarası gerekli.")
        now_iso = _iso(self._now())
        with self._lock, self._connect() as db:
            cursor = db.execute(
                "UPDATE notifications SET status='dismissed',dismissed_at=?,updated_at=? "
                "WHERE id=? AND status IN ('unread','read','resolved')",
                (now_iso, now_iso, notification_id),
            )
            return cursor.rowcount == 1

    def status(self) -> dict[str, Any]:
        data = self.list_notifications(limit=1)
        return {
            "enabled": True,
            "unread_count": data["unread_count"],
            "deferred_count": data["deferred_count"],
            "active_count": data["active_count"],
            "pending_unread_count": data["pending_unread_count"],
            "settings": data["settings"],
        }

    def close(self) -> None:
        tokens, self._tokens = self._tokens, []
        for token in tokens:
            self._bus.unsubscribe(token)
