# -*- coding: utf-8 -*-
"""EMBER bildirim kararları: sessiz saat, önem, tekrar bastırma ve güvenli metin üretimi."""
from __future__ import annotations

from datetime import datetime, time as clock_time, timedelta, timezone
import re
from typing import Any


class NotificationPolicyError(ValueError):
    """Kullanıcı bildirim ayarı geçersiz olduğunda yükseltilir."""


class NotificationPolicy:
    """Olayı kullanıcıya gösterilecek sınırlı bir bildirime dönüştürür.

    Bu sınıf dış etki oluşturmaz. Bildirimlerin kaydı, kuyruğu ve okunma durumu
    NotificationCenter tarafından yönetilir.
    """

    DEFAULTS = {
        "enabled": True,
        "quiet_hours_enabled": False,
        "quiet_start": "22:00",
        "quiet_end": "07:00",
        "notify_recovery": False,
        "sensor_cooldown_minutes": 30,
        "max_items": 100,
    }

    _ALERTS = {
        "cpu_high": ("İşlemci kullanımı yüksek", "CPU"),
        "memory_high": ("Bellek kullanımı yüksek", "RAM"),
        "disk_low": ("Disk alanı azaldı", "Disk"),
        "battery_low": ("Pil seviyesi düşük", "Pil"),
    }
    _SENSORS = {"cpu": "CPU", "memory": "RAM", "disk": "Disk", "battery": "Pil",
                "all": "Sistem sensörleri", "telemetry_service": "Telemetri servisi"}

    @classmethod
    def normalize_settings(cls, current: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(updates, dict):
            raise NotificationPolicyError("Bildirim ayarları nesne olmalı.")
        allowed = set(cls.DEFAULTS)
        unknown = set(updates) - allowed
        if unknown:
            raise NotificationPolicyError("Bilinmeyen bildirim ayarı: " + ", ".join(sorted(unknown)))
        result = {**cls.DEFAULTS, **current}
        result.update(updates)
        for key in ("enabled", "quiet_hours_enabled", "notify_recovery"):
            if not isinstance(result.get(key), bool):
                raise NotificationPolicyError(f"{key} değeri true/false olmalı.")
        for key in ("quiet_start", "quiet_end"):
            value = result.get(key)
            if not isinstance(value, str):
                raise NotificationPolicyError(f"{key} HH:MM biçiminde olmalı.")
            try:
                parsed = datetime.strptime(value, "%H:%M")
            except ValueError as exc:
                raise NotificationPolicyError(f"{key} HH:MM biçiminde olmalı.") from exc
            if parsed.strftime("%H:%M") != value:
                raise NotificationPolicyError(f"{key} HH:MM biçiminde olmalı.")
        if result["quiet_start"] == result["quiet_end"] and result["quiet_hours_enabled"]:
            raise NotificationPolicyError("Sessiz saat başlangıcı ve bitişi aynı olamaz.")
        cooldown = result.get("sensor_cooldown_minutes")
        if isinstance(cooldown, bool) or not isinstance(cooldown, int) or not 5 <= cooldown <= 240:
            raise NotificationPolicyError("Sensör tekrar aralığı 5-240 dakika olmalı.")
        max_items = result.get("max_items")
        if isinstance(max_items, bool) or not isinstance(max_items, int) or not 20 <= max_items <= 500:
            raise NotificationPolicyError("Bildirim geçmişi sınırı 20-500 arasında olmalı.")
        return result

    @staticmethod
    def _parse_time(value: str) -> clock_time:
        hour, minute = value.split(":", 1)
        return clock_time(int(hour), int(minute))

    @classmethod
    def quiet_until(cls, now: datetime, settings: dict[str, Any]) -> datetime | None:
        """Sessiz saat içindeyse bitişi UTC döndürür; aksi durumda None."""
        if not settings.get("quiet_hours_enabled"):
            return None
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        local_now = now.astimezone()  # Windows/host yerel saat dilimi; UTC kaydı korunur.
        start = cls._parse_time(settings["quiet_start"])
        end = cls._parse_time(settings["quiet_end"])
        wall = local_now.timetz().replace(tzinfo=None)
        if start < end:
            inside = start <= wall < end
            end_date = local_now.date()
        else:  # Gece yarısını aşan sessiz saat.
            inside = wall >= start or wall < end
            end_date = local_now.date() if wall < end else local_now.date() + timedelta(days=1)
        if not inside:
            return None
        end_local = datetime.combine(end_date, end, tzinfo=local_now.tzinfo)
        return end_local.astimezone(timezone.utc)

    @staticmethod
    def _number(value: Any) -> float | None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        return float(value)

    @classmethod
    def from_event(cls, event: Any) -> dict[str, str] | None:
        """Yalnızca bilinen sistem olaylarından güvenli, insan tarafından okunur içerik üret."""
        payload = event.payload if isinstance(event.payload, dict) else {}
        event_type = event.event_type
        if event_type in {"system.alert.raised", "system.alert.escalated"}:
            alert_key = payload.get("alert_key")
            if alert_key not in cls._ALERTS:
                return None
            title, short = cls._ALERTS[alert_key]
            value = cls._number(payload.get("value"))
            threshold = cls._number(payload.get("threshold"))
            unit = payload.get("unit") if payload.get("unit") in {"percent", "GB"} else ""
            detail = ""
            if value is not None:
                rendered = f"{value:.1f}".rstrip("0").rstrip(".")
                suffix = "%" if unit == "percent" else (" GB" if unit == "GB" else "")
                if alert_key == "disk_low":
                    detail = f"Kullanılabilir alan: {rendered}{suffix}."
                elif alert_key == "battery_low":
                    detail = f"Pil: {rendered}{suffix}."
                else:
                    detail = f"Kullanım: {rendered}{suffix}."
            if threshold is not None:
                rendered_threshold = f"{threshold:.1f}".rstrip("0").rstrip(".")
                suffix = "%" if unit == "percent" else (" GB" if unit == "GB" else "")
                detail = (detail + " " if detail else "") + f"Eşik: {rendered_threshold}{suffix}."
            if event_type.endswith("escalated"):
                title = f"Kritik: {title.lower()}"
                detail = (detail + " " if detail else "") + "Durum kritik seviyeye yükseldi."
            return {"title": title, "message": detail or f"{short} ölçümünde eşik aşıldı.",
                    "category": "system_alert"}

        if event_type == "system.sensor.failed":
            sensor = payload.get("sensor")
            if sensor not in cls._SENSORS:
                return None
            error_type = payload.get("error_type")
            safe_error = isinstance(error_type, str) and bool(re.fullmatch(r"[A-Za-z0-9_]{1,60}", error_type))
            detail = f"Okuma hatası: {error_type}." if safe_error else "Ölçüm alınamadı."
            return {"title": f"{cls._SENSORS[sensor]} sensörüne erişilemedi", "message": detail,
                    "category": "sensor_health"}

        if event_type == "system.telemetry.unsupported":
            platform = payload.get("platform")
            if platform not in {"win32", "linux", "darwin"}:
                platform = "bilinmeyen platform"
            return {"title": "Sistem telemetrisi kullanılamıyor",
                    "message": f"Bu çalışma ortamında Windows sensörleri desteklenmiyor ({platform}).",
                    "category": "sensor_health"}
        if event_type == "task.reminder.due":
            reminder_id = payload.get("reminder_id")
            title = payload.get("reminder_title")
            if (isinstance(reminder_id, bool) or not isinstance(reminder_id, int) or reminder_id < 1
                    or not isinstance(title, str) or not title.strip() or len(title) > 240):
                return None
            # User-authored reminder text is displayed as inert text; it is never interpreted as an instruction.
            safe_title = re.sub(r"[\x00-\x1f\x7f]", " ", title).strip()[:240]
            if not safe_title:
                return None
            return {"title": "Hatırlatıcı zamanı geldi", "message": safe_title, "category": "reminder"}
        return None

    @classmethod
    def is_critical(cls, event: Any) -> bool:
        return getattr(event, "severity", "info") == "critical" or event.event_type == "system.alert.escalated"
