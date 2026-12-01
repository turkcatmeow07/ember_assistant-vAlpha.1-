# -*- coding: utf-8 -*-
"""Windows için salt-okunur sistem telemetrisi (yalnızca standart kütüphane).

Toplanan alanlar: CPU, fiziksel bellek, yalnızca bu süreç için çalışma kümesi/özel
bellek, sistem diski ve varsa pil. Ağ, dosya adları, kullanıcı adı, seri numarası
veya çalışan süreç listesi toplanmaz.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import ctypes
import os
import shutil
import sys
from typing import Any, Protocol

_GB = 1024 ** 3


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class TelemetrySnapshot:
    status: str
    platform: str
    observed_at: str
    metrics: dict[str, Any]
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "platform": self.platform,
            "observed_at": self.observed_at,
            "metrics": dict(self.metrics),
            "warnings": list(self.warnings),
        }


class TelemetryApi(Protocol):
    def cpu_percent(self) -> float | None: ...
    def memory(self) -> dict[str, float]: ...
    def process_memory(self) -> dict[str, float]: ...
    def disk(self) -> dict[str, float]: ...
    def battery(self) -> dict[str, Any] | None: ...


class _WindowsNativeApi:
    """Win32 API sarmalayıcısı. Donanımda yalnızca okuma çağrıları yapar."""

    def __init__(self) -> None:
        if os.name != "nt":
            raise OSError("Windows telemetrisi yalnızca Windows üzerinde kullanılabilir.")
        from ctypes import wintypes

        class FILETIME(ctypes.Structure):
            _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [
                ("ACLineStatus", wintypes.BYTE), ("BatteryFlag", wintypes.BYTE),
                ("BatteryLifePercent", wintypes.BYTE), ("SystemStatusFlag", wintypes.BYTE),
                ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD),
            ]

        class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t),
            ]

        self._FILETIME = FILETIME
        self._MEMORYSTATUSEX = MEMORYSTATUSEX
        self._SYSTEM_POWER_STATUS = SYSTEM_POWER_STATUS
        self._PROCESS_MEMORY_COUNTERS_EX = PROCESS_MEMORY_COUNTERS_EX
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel32.GetSystemTimes.argtypes = [
            ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME)
        ]
        self._kernel32.GetSystemTimes.restype = wintypes.BOOL
        self._kernel32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
        self._kernel32.GlobalMemoryStatusEx.restype = wintypes.BOOL
        self._kernel32.GetSystemPowerStatus.argtypes = [ctypes.POINTER(SYSTEM_POWER_STATUS)]
        self._kernel32.GetSystemPowerStatus.restype = wintypes.BOOL
        self._kernel32.GetCurrentProcess.argtypes = []
        self._kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        self._psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self._psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD,
        ]
        self._psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        self._last_cpu: tuple[int, int, int] | None = None

    @staticmethod
    def _filetime_value(value: Any) -> int:
        return (int(value.dwHighDateTime) << 32) | int(value.dwLowDateTime)

    def cpu_percent(self) -> float | None:
        idle = self._FILETIME()
        kernel = self._FILETIME()
        user = self._FILETIME()
        if not self._kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            raise ctypes.WinError(ctypes.get_last_error())
        current = (
            self._filetime_value(idle),
            self._filetime_value(kernel),
            self._filetime_value(user),
        )
        previous = self._last_cpu
        self._last_cpu = current
        if previous is None:
            return None  # İlk ölçüm yalnızca başlangıç sayacını kurar.
        idle_delta = max(0, current[0] - previous[0])
        kernel_delta = max(0, current[1] - previous[1])
        user_delta = max(0, current[2] - previous[2])
        total = kernel_delta + user_delta
        if total <= 0:
            return None
        busy = max(0, total - idle_delta)
        return round(max(0.0, min(100.0, busy * 100.0 / total)), 1)

    def memory(self) -> dict[str, float]:
        status = self._MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)
        if not self._kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise ctypes.WinError(ctypes.get_last_error())
        total = int(status.ullTotalPhys)
        available = int(status.ullAvailPhys)
        used = max(0, total - available)
        return {
            "percent": round(float(status.dwMemoryLoad), 1),
            "used_gb": round(used / _GB, 2),
            "total_gb": round(total / _GB, 2),
            "available_gb": round(available / _GB, 2),
        }

    def process_memory(self) -> dict[str, float]:
        """Measure only the current Ember process; never enumerate other processes."""
        counters = self._PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = ctypes.sizeof(counters)
        if not self._psapi.GetProcessMemoryInfo(
                self._kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        mib = 1024 ** 2
        return {
            "working_set_mb": round(int(counters.WorkingSetSize) / mib, 1),
            "private_mb": round(int(counters.PrivateUsage) / mib, 1),
        }

    def disk(self) -> dict[str, float]:
        root = (os.environ.get("SystemDrive") or "C:").rstrip("\\/") + "\\"
        usage = shutil.disk_usage(root)
        total = int(usage.total)
        free = int(usage.free)
        used = max(0, total - free)
        return {
            "used_percent": round((used * 100.0 / total) if total else 0.0, 1),
            "free_percent": round((free * 100.0 / total) if total else 0.0, 1),
            "free_gb": round(free / _GB, 2),
            "total_gb": round(total / _GB, 2),
        }

    def battery(self) -> dict[str, Any] | None:
        status = self._SYSTEM_POWER_STATUS()
        if not self._kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            raise ctypes.WinError(ctypes.get_last_error())
        flag = int(status.BatteryFlag)
        percent = int(status.BatteryLifePercent)
        # 128 = sistemde pil yok; 255 = pil yüzdesi bilinmiyor.
        if flag == 128:
            return {"present": False}
        on_ac = int(status.ACLineStatus) == 1
        present: bool | None = None if flag == 255 and percent == 255 else True
        return {
            "present": present,
            "percent": None if percent == 255 else float(percent),
            "on_ac": on_ac,
            "charging": bool(flag & 8),
            "discharging": int(status.ACLineStatus) == 0,
        }


class WindowsTelemetry:
    """Win32 API'lerinden ölçüm alan, platform dışını açıkça bildiren adaptör.

    `api` parametresi yalnızca testlerde sahte bir Windows API sağlamaya yarar.
    Gerçek kullanımda platform kontrolü atlanmaz.
    """

    def __init__(self, api: TelemetryApi | None = None) -> None:
        self.platform = sys.platform
        self._api = api
        if self._api is None and os.name == "nt":
            self._api = _WindowsNativeApi()

    @property
    def supported(self) -> bool:
        return self._api is not None

    def sample(self) -> TelemetrySnapshot:
        now = _utc_now()
        if self._api is None:
            return TelemetrySnapshot(
                status="unsupported", platform=self.platform, observed_at=now,
                metrics={}, warnings=("platform_not_windows",),
            )

        metrics: dict[str, Any] = {}
        warnings: list[str] = []
        readers = (
            ("cpu", self._api.cpu_percent),
            ("memory", self._api.memory),
            ("process_memory", getattr(self._api, "process_memory", None)),
            ("disk", self._api.disk),
            ("battery", self._api.battery),
        )
        for name, reader in readers:
            if reader is None:
                continue  # Eski/test adaptörleri süreç metriğini sağlamıyorsa sistem ölçümleri kullanılabilir.
            try:
                value = reader()
                if name == "cpu":
                    if value is not None:
                        cpu = float(value)
                        if 0 <= cpu <= 100:
                            metrics["cpu_percent"] = round(cpu, 1)
                        else:
                            warnings.append("cpu_value_out_of_range")
                elif name == "battery":
                    if value is not None:
                        metrics["battery"] = dict(value)
                elif value is not None:
                    metrics[name] = dict(value)
            except Exception as exc:  # Bir sensör arızası diğer ölçümleri düşürmesin.
                warnings.append(f"{name}_read_failed:{type(exc).__name__}")

        expected_groups = {"memory", "disk"}
        if not metrics:
            status = "error"
        elif expected_groups.issubset(metrics) and not warnings:
            status = "ok"
        else:
            status = "partial"
        return TelemetrySnapshot(
            status=status, platform=self.platform, observed_at=now,
            metrics=metrics, warnings=tuple(warnings),
        )
