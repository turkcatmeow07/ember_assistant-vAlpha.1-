# -*- coding: utf-8 -*-
"""Telemetri eşikleri, süreklilik, önem yükseltme ve toparlanma histerezisi."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AlertTransition:
    event_type: str
    severity: str
    payload: dict[str, Any]


class ThresholdEngine:
    """Gözlemleri olay adaylarına çevirir; bildirim veya dış işlem başlatmaz."""

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}
        self._active: dict[str, str] = {}

    @staticmethod
    def _num(mapping: dict[str, Any], key: str) -> float | None:
        value = mapping.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        return float(value)

    def evaluate(self, metrics: dict[str, Any]) -> list[AlertTransition]:
        transitions: list[AlertTransition] = []
        cpu = self._num(metrics, "cpu_percent")
        memory = metrics.get("memory") if isinstance(metrics.get("memory"), dict) else {}
        disk = metrics.get("disk") if isinstance(metrics.get("disk"), dict) else {}
        battery = metrics.get("battery") if isinstance(metrics.get("battery"), dict) else {}

        self._sustained(
            transitions, key="cpu_high", value=cpu, threshold=90.0,
            clear_below=80.0, samples=3, metric="cpu.percent", unit="percent",
        )
        self._sustained(
            transitions, key="memory_high", value=self._num(memory, "percent"), threshold=90.0,
            clear_below=85.0, samples=2, metric="memory.percent", unit="percent",
        )

        disk_free_percent = self._num(disk, "free_percent")
        disk_free_gb = self._num(disk, "free_gb")
        disk_level: str | None = None
        disk_value: float | None = None
        disk_threshold: float | None = None
        disk_unit = "percent"
        if (disk_free_percent is not None and disk_free_percent <= 5.0) or (disk_free_gb is not None and disk_free_gb <= 2.0):
            disk_level = "critical"
            if disk_free_percent is not None and disk_free_percent <= 5.0:
                disk_value, disk_threshold = disk_free_percent, 5.0
            else:
                disk_value, disk_threshold, disk_unit = disk_free_gb, 2.0, "GB"
        elif (disk_free_percent is not None and disk_free_percent <= 10.0) or (disk_free_gb is not None and disk_free_gb <= 5.0):
            disk_level = "warning"
            if disk_free_percent is not None and disk_free_percent <= 10.0:
                disk_value, disk_threshold = disk_free_percent, 10.0
            else:
                disk_value, disk_threshold, disk_unit = disk_free_gb, 5.0, "GB"
        disk_recovered = (
            (disk_free_percent is not None and disk_free_percent > 12.0)
            and (disk_free_gb is None or disk_free_gb > 6.0)
        )
        self._levelled(
            transitions, key="disk_low", level=disk_level, recovered=disk_recovered,
            metric="disk.free", value=disk_value, threshold=disk_threshold, unit=disk_unit,
        )

        if "battery" in metrics:
            battery_present = battery.get("present") is True
            battery_percent = self._num(battery, "percent")
            battery_discharging = battery.get("discharging") is True and battery.get("on_ac") is not True
            battery_level: str | None = None
            if battery_present and battery_discharging and battery_percent is not None:
                if battery_percent <= 10.0:
                    battery_level = "critical"
                elif battery_percent <= 20.0:
                    battery_level = "warning"
            battery_recovered = (
                battery.get("on_ac") is True
                or (battery_percent is not None and battery_percent > 25.0)
                or battery.get("present") is False
            )
            self._levelled(
                transitions, key="battery_low", level=battery_level, recovered=battery_recovered,
                metric="battery.percent", value=battery_percent,
                threshold=10.0 if battery_level == "critical" else 20.0,
                unit="percent",
            )
        return transitions

    def _sustained(
        self,
        transitions: list[AlertTransition], *, key: str, value: float | None,
        threshold: float, clear_below: float, samples: int, metric: str, unit: str,
    ) -> None:
        if value is None:
            return  # Eksik ölçüm, alarmı ne yükseltir ne de temizler.
        if value >= threshold:
            self._counters[key] = self._counters.get(key, 0) + 1
            level = "critical" if value >= 97.0 and key == "memory_high" else "warning"
            if self._counters[key] >= samples:
                self._levelled(
                    transitions, key=key, level=level, recovered=False,
                    metric=metric, value=value, threshold=threshold, unit=unit,
                )
        else:
            self._counters[key] = 0
            if value < clear_below:
                self._levelled(
                    transitions, key=key, level=None, recovered=True,
                    metric=metric, value=value, threshold=clear_below, unit=unit,
                )

    def _levelled(
        self, transitions: list[AlertTransition], *, key: str, level: str | None,
        recovered: bool, metric: str, value: float | None, threshold: float | None,
        unit: str,
    ) -> None:
        previous = self._active.get(key)
        if recovered:
            if previous is not None:
                self._active.pop(key, None)
                self._counters[key] = 0
                transitions.append(AlertTransition(
                    event_type="system.alert.cleared", severity="info",
                    payload={"alert_key": key, "metric": metric, "value": value,
                             "threshold": threshold, "unit": unit, "previous_level": previous},
                ))
            return
        if level not in {"warning", "critical"}:
            return
        if previous is None:
            self._active[key] = level
            event_type = "system.alert.raised"
        elif previous == "warning" and level == "critical":
            self._active[key] = level
            event_type = "system.alert.escalated"
        else:
            return  # Aynı alarmı her örnekle tekrar üretme.
        transitions.append(AlertTransition(
            event_type=event_type,
            severity=level,
            payload={"alert_key": key, "metric": metric, "value": value,
                     "threshold": threshold, "unit": unit, "level": level},
        ))

    def status(self) -> dict[str, Any]:
        return {"active_alerts": dict(self._active), "sample_counters": dict(self._counters)}
