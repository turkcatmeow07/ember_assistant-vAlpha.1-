# -*- coding: utf-8 -*-
"""Düşük frekanslı telemetri toplayıcısı ve dünya modeli adaptörü."""
from __future__ import annotations

from datetime import datetime, timezone
from copy import deepcopy
from pathlib import Path
import threading
from typing import Any

from .thresholds import ThresholdEngine
from .windows_telemetry import TelemetrySnapshot, WindowsTelemetry


class TelemetryService:
    def __init__(
        self,
        core: Any,
        *,
        interval_seconds: int = 30,
        adapter: WindowsTelemetry | None = None,
    ) -> None:
        if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, int) or not 10 <= interval_seconds <= 600:
            raise ValueError("Telemetri aralığı 10-600 saniye olmalı.")
        self.core = core
        self.interval_seconds = interval_seconds
        self.adapter = adapter or WindowsTelemetry()
        self.thresholds = ThresholdEngine()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.RLock()
        self._poll_lock = threading.Lock()
        self._started = False
        self._last_sample_at: str | None = None
        self._last_status = "stopped"
        self._last_error: str | None = None
        self._sample_count = 0
        self._last_metrics: dict[str, Any] = {}

    def start(self) -> dict[str, Any]:
        with self._lock:
            if self._started:
                return self.status()
            if not self.adapter.supported:
                self._last_status = "unsupported"
                self.core.event_bus.publish(
                    "system.telemetry.unsupported", source="telemetry_service",
                    severity="notice", payload={"platform": self.adapter.platform, "reason": "platform_not_windows"},
                )
                return self.status()
            self._started = True
            self._stop.clear()
            self._last_status = "starting"
            self.core.event_bus.publish(
                "system.telemetry.started", source="telemetry_service",
                payload={"interval_seconds": self.interval_seconds},
            )
            # İlk CPU sayacı kurulumu yapılır; sonraki örneklerde anlamlı yüzde hesaplanır.
            self.poll_once()
            self._thread = threading.Thread(target=self._run, name="EmberTelemetry", daemon=True)
            self._thread.start()
            self._last_status = "running"
            return self.status()

    def _run(self) -> None:
        while not self._stop.wait(self.interval_seconds):
            self.poll_once()

    def poll_once(self) -> TelemetrySnapshot:
        # Aynı anda manuel tanı çağrısı ve worker örneklemesi yapılmasını önle.
        with self._poll_lock:
            return self._poll_once_locked()

    def _poll_once_locked(self) -> TelemetrySnapshot:
        try:
            snapshot = self.adapter.sample()
            self._last_sample_at = snapshot.observed_at
            self._last_status = snapshot.status
            self._last_metrics = deepcopy(snapshot.metrics) if snapshot.status in {"ok", "partial"} else {}
            if snapshot.status == "unsupported":
                self.core.event_bus.publish(
                    "system.telemetry.unsupported", source="telemetry_service",
                    severity="notice", payload={"platform": snapshot.platform, "reason": "platform_not_windows"},
                )
                return snapshot
            if snapshot.status == "error":
                self._last_error = "all_sensors_unavailable"
                self.core.event_bus.publish(
                    "system.sensor.failed", source="windows_telemetry", severity="warning",
                    payload={"sensor": "all", "error_type": "SensorReadError"},
                )
                return snapshot
            self._publish_facts(snapshot)
            transitions = self.thresholds.evaluate(snapshot.metrics)
            for transition in transitions:
                self.core.event_bus.publish(
                    transition.event_type, source="telemetry_thresholds",
                    severity=transition.severity, payload=transition.payload,
                )
            for warning in snapshot.warnings:
                sensor_name = warning.split(":", 1)[0].removesuffix("_read_failed")
                if sensor_name not in {"cpu", "memory", "disk", "battery"}:
                    sensor_name = "all"
                self.core.event_bus.publish(
                    "system.sensor.failed", source="windows_telemetry", severity="warning",
                    payload={"sensor": sensor_name,
                             "error_type": warning.split(":", 1)[1] if ":" in warning else "SensorReadError"},
                )
            self._sample_count += 1
            self.core.event_bus.publish(
                "system.telemetry.sampled", source="telemetry_service",
                payload={"status": snapshot.status, "metric_count": len(snapshot.metrics)},
            )
            self._last_error = None
            return snapshot
        except Exception as exc:  # Sensör servisi sohbeti veya ana süreci düşürmemeli.
            self._last_status = "error"
            self._last_error = type(exc).__name__
            self.core.event_bus.publish(
                "system.sensor.failed", source="telemetry_service", severity="warning",
                payload={"sensor": "telemetry_service", "error_type": type(exc).__name__},
            )
            return TelemetrySnapshot(
                status="error", platform=self.adapter.platform,
                observed_at=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                metrics={}, warnings=(f"service_error:{type(exc).__name__}",),
            )

    def _set_fact(self, key: str, value: Any, observed_at: datetime, ttl: int) -> None:
        self.core.set_fact(
            key, value, source="windows_telemetry", observed_at=observed_at,
            expires_in=ttl, confidence=0.99, trust="trusted", sensitivity="public",
            prompt_visible=True,
        )

    def _publish_facts(self, snapshot: TelemetrySnapshot) -> None:
        observed_at = datetime.fromisoformat(snapshot.observed_at.replace("Z", "+00:00"))
        ttl = max(90, self.interval_seconds * 3)
        metrics = snapshot.metrics
        # Her sensör ailesini tek olguda tut: prompt bağlamı küçük ve tutarlı kalsın.
        if "cpu_percent" in metrics:
            self._set_fact("system.cpu", {"percent": metrics["cpu_percent"]}, observed_at, ttl)
        memory = metrics.get("memory")
        if isinstance(memory, dict):
            self._set_fact("system.memory", memory, observed_at, ttl)
        disk = metrics.get("disk")
        if isinstance(disk, dict):
            self._set_fact("system.disk.system", disk, observed_at, ttl)
        battery = metrics.get("battery")
        if isinstance(battery, dict):
            self._set_fact("system.battery", battery, observed_at, ttl)

    def status(self) -> dict[str, Any]:
        with self._lock:
            thread_alive = bool(self._thread and self._thread.is_alive())
            values = {
                "supported": self.adapter.supported,
                "running": thread_alive,
                "status": self._last_status,
                "interval_seconds": self.interval_seconds,
                "last_sample_at": self._last_sample_at,
                "last_error": self._last_error,
                "sample_count": self._sample_count,
            }
        with self._poll_lock:
            values["thresholds"] = self.thresholds.status()
            values["latest_metrics"] = deepcopy(self._last_metrics)
        return values

    def stop(self, timeout: float = 2.0) -> None:
        with self._lock:
            thread = self._thread
            if not self._started:
                return
            self._stop.set()
        if thread and thread.is_alive():
            thread.join(timeout=max(0.1, min(float(timeout), 10.0)))
        with self._lock:
            self._started = False
            self._last_status = "stopped"
            self._thread = None
        self.core.event_bus.publish("system.telemetry.stopped", source="telemetry_service")
