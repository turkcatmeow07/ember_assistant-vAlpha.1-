# -*- coding: utf-8 -*-
"""Windows CPU/RAM/disk/pil telemetrisini salt-okunur biçimde ölçer."""
from __future__ import annotations

import argparse
from datetime import datetime
import http.client
import json
import math
from pathlib import Path
import socket
import statistics
import sys
import time
from typing import Any

APP = Path(__file__).resolve().parents[1]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

from cekirdek import TelemetrySnapshot, WindowsTelemetry  # noqa: E402

EMBER_TELEMETRY_HOST = "127.0.0.1"
EMBER_TELEMETRY_PORT = 8765
EMBER_TELEMETRY_PATH = "/yerel/telemetri"
EMBER_TELEMETRY_TIMEOUT_SECONDS = 1.0
EMBER_TELEMETRY_MAX_BYTES = 8192
MAX_PROFILE_SECONDS = 600.0


def _number(mapping: Any, key: str) -> float | None:
    if not isinstance(mapping, dict):
        return None
    value = mapping.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _bounded_number(value: Any, maximum: float) -> float | None:
    number = _number({"value": value}, "value")
    if number is None or not 0.0 <= number <= maximum:
        return None
    return number


def _sanitize_ember_payload(payload: Any) -> dict[str, Any] | None:
    """Keep only known local runtime fields; discard every other response field."""
    if not isinstance(payload, dict):
        return None
    metrics = payload.get("metrics")
    capacity = payload.get("resource_capacity")
    if not isinstance(metrics, dict) or not isinstance(capacity, dict):
        return None
    process = metrics.get("process_memory") if isinstance(metrics.get("process_memory"), dict) else {}
    status = payload.get("status")
    if not isinstance(status, str) or status not in {
        "starting", "running", "stopped", "unsupported", "error", "unknown",
    }:
        status = "unknown"
    interval = payload.get("interval_seconds")
    if isinstance(interval, bool) or not isinstance(interval, int) or not 10 <= interval <= 600:
        interval = None
    sample_count = payload.get("sample_count")
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 0:
        sample_count = 0
    observed_at = payload.get("last_sample_at")
    if isinstance(observed_at, str) and len(observed_at) <= 64:
        try:
            datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except ValueError:
            observed_at = None
    else:
        observed_at = None

    capacity_status = capacity.get("status")
    if not isinstance(capacity_status, str) or capacity_status not in {"normal", "constrained", "unknown"}:
        capacity_status = "unknown"
    reason = capacity.get("reason")
    if not isinstance(reason, str) or reason not in {
        "trusted_local_measurement_unavailable", "cpu_pressure", "memory_pressure",
        "within_measured_budget", "unknown",
    }:
        reason = "unknown"
    parallelism = capacity.get("max_parallel_subagents")
    if isinstance(parallelism, bool) or not isinstance(parallelism, int) or parallelism not in {1, 2}:
        parallelism = 1

    return {
        "status": status,
        "running": payload.get("running") is True,
        "supported": payload.get("supported") is True,
        "interval_seconds": interval,
        "last_sample_at": observed_at,
        "sample_count": min(sample_count, 1_000_000_000),
        "metrics": {
            "cpu_percent": _bounded_number(metrics.get("cpu_percent"), 100.0),
            "memory_percent": _bounded_number(metrics.get("memory_percent"), 100.0),
            "memory_available_gb": _bounded_number(metrics.get("memory_available_gb"), 1024.0),
            "process_working_set_mb": _bounded_number(process.get("working_set_mb"), 1_048_576.0),
            "process_private_mb": _bounded_number(process.get("private_mb"), 1_048_576.0),
        },
        "resource_capacity": {
            "status": capacity_status,
            "max_parallel_subagents": parallelism,
            "reason": reason,
        },
    }


def poll_ember_telemetry() -> dict[str, Any]:
    """Poll the fixed loopback endpoint; never launch Ember or use a proxy/remote host."""
    connection = http.client.HTTPConnection(
        EMBER_TELEMETRY_HOST, EMBER_TELEMETRY_PORT, timeout=EMBER_TELEMETRY_TIMEOUT_SECONDS,
    )
    try:
        connection.request(
            "GET", EMBER_TELEMETRY_PATH,
            headers={"X-Ember": "1", "Accept": "application/json"},
        )
        response = connection.getresponse()
        if response.status != 200:
            return {"request_status": "http_error", "http_status": int(response.status)}
        raw = response.read(EMBER_TELEMETRY_MAX_BYTES + 1)
    except ConnectionRefusedError:
        return {"request_status": "connection_refused"}
    except (socket.timeout, TimeoutError):
        return {"request_status": "timeout"}
    except (OSError, http.client.HTTPException):
        return {"request_status": "unavailable"}
    finally:
        try:
            connection.close()
        except OSError:
            pass

    if len(raw) > EMBER_TELEMETRY_MAX_BYTES:
        return {"request_status": "response_too_large"}
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"request_status": "invalid_json"}
    sanitized = _sanitize_ember_payload(payload)
    if sanitized is None:
        return {"request_status": "invalid_contract"}
    return {"request_status": "ok", "service": sanitized}


def ember_profile_summary(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize distinct service samples, ignoring repeated polls of one telemetry reading."""
    request_counts: dict[str, int] = {}
    service_counts: dict[str, int] = {}
    distinct: dict[tuple[str, int], dict[str, Any]] = {}
    ready_polls = 0
    for sample in samples:
        request_status = sample.get("request_status", "unavailable")
        request_counts[request_status] = request_counts.get(request_status, 0) + 1
        service = sample.get("service") if request_status == "ok" else None
        if not isinstance(service, dict):
            continue
        service_status = service.get("status", "unknown")
        service_counts[service_status] = service_counts.get(service_status, 0) + 1
        if (service.get("running") is True and service.get("sample_count", 0) > 0
                and isinstance(service.get("last_sample_at"), str)):
            ready_polls += 1
            distinct.setdefault((service["last_sample_at"], service["sample_count"]), service)

    metric_values: dict[str, list[float]] = {
        "cpu_percent": [], "memory_percent": [], "memory_available_gb": [],
        "process_working_set_mb": [], "process_private_mb": [],
    }
    capacity_counts: dict[str, int] = {}
    observations = []
    for (observed_at, sample_count), service in distinct.items():
        for name, value in service["metrics"].items():
            if value is not None and name in metric_values:
                metric_values[name].append(value)
        capacity_status = service["resource_capacity"]["status"]
        capacity_counts[capacity_status] = capacity_counts.get(capacity_status, 0) + 1
        observations.append({
            "last_sample_at": observed_at,
            "sample_count": sample_count,
            "interval_seconds": service["interval_seconds"],
            "resource_capacity_status": capacity_status,
        })

    metrics = {
        name: {
            "valid_samples": len(values),
            "min": min(values) if values else None,
            "median": statistics.median(values) if values else None,
            "max": max(values) if values else None,
        }
        for name, values in metric_values.items()
    }
    has_metrics = any(item["valid_samples"] for item in metrics.values())
    status = "ok" if len(distinct) >= 2 and has_metrics else "insufficient_unique_samples"
    return {
        "status": status,
        "poll_count": len(samples),
        "request_status_counts": request_counts,
        "service_status_counts": service_counts,
        "unique_samples": len(distinct),
        "repeated_polls_ignored": max(0, ready_polls - len(distinct)),
        "resource_capacity_status_counts": capacity_counts,
        "observations": observations,
        "metrics": metrics,
    }


def profile_summary(profile: str, snapshots: list[TelemetrySnapshot]) -> dict[str, Any]:
    """Summarize bounded system samples without writing them to disk."""
    metric_values: dict[str, list[float]] = {
        "cpu_percent": [], "memory_percent": [], "memory_available_gb": [],
    }
    status_counts: dict[str, int] = {}
    warnings: list[str] = []
    for snapshot in snapshots:
        status_counts[snapshot.status] = status_counts.get(snapshot.status, 0) + 1
        metrics = snapshot.metrics if isinstance(snapshot.metrics, dict) else {}
        for name, mapping, key in (
            ("cpu_percent", metrics, "cpu_percent"),
            ("memory_percent", metrics.get("memory"), "percent"),
            ("memory_available_gb", metrics.get("memory"), "available_gb"),
        ):
            value = _number(mapping, key)
            if value is not None:
                metric_values[name].append(value)
        warnings.extend(warning for warning in snapshot.warnings if isinstance(warning, str))

    summary = {}
    for name, values in metric_values.items():
        summary[name] = {
            "valid_samples": len(values),
            "min": min(values) if values else None,
            "median": statistics.median(values) if values else None,
            "max": max(values) if values else None,
        }
    return {
        "phase": profile,
        "sample_count": len(snapshots),
        "started_at": snapshots[0].observed_at if snapshots else None,
        "finished_at": snapshots[-1].observed_at if snapshots else None,
        "status_counts": status_counts,
        "metrics": summary,
        "warnings": list(dict.fromkeys(warnings)),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Windows sistem RAM/CPU ölçümü; kayıt veya uygulama başlatma yapmaz.",
        epilog=("Tekrarlı profil: --profile startup|idle|usage --samples 2..60 --interval 1..600. "
                "--ember, çalışan Ember'ın yalnız yerel telemetri uç noktasını örnekler; uygulamayı başlatmaz. "
                "Tekrarlanan uygulama örnekleri ikinci kez sayılmaz."),
    )
    parser.add_argument("--profile", choices=("startup", "idle", "usage"),
                        help="Ölçüme verilecek kullanıcı etiketi; yeni bir süreç başlatmaz.")
    parser.add_argument("--samples", type=int, help="Toplam sistem örneği (2-60).")
    parser.add_argument("--interval", type=float,
                        help="Örnekler arasındaki saniye (1-600; toplam süre en çok 600 sn).")
    parser.add_argument("--ember", action="store_true",
                        help="Çalışan Ember'ın 127.0.0.1:8765 yerel telemetrisini de ölç; uygulamayı başlatmaz.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    sensor = WindowsTelemetry()
    if not sensor.supported:
        print("TELEMETRI: unsupported — bu tanı yalnızca Windows içindir.")
        return 3

    if args.profile is None:
        if args.samples is not None or args.interval is not None or args.ember:
            parser.error("--samples, --interval ve --ember yalnız --profile ile kullanılabilir.")
        first = sensor.sample()
        time.sleep(1.0)  # CPU sayaçlarının iki ölçüm arasındaki farkını alabilmek için.
        second = sensor.sample()
        print("EMBER Windows Telemetri Tanısı")
        print("Durum:", second.status)
        print("Ölçüm zamanı:", second.observed_at)
        print(json.dumps(second.metrics, ensure_ascii=False, indent=2))
        if second.warnings:
            print("Uyarılar:", ", ".join(second.warnings))
        if second.status == "error":
            return 2
        if "cpu_percent" not in second.metrics:
            print("CPU: İlk iki ölçümden sonra yüzde alınamadı.")
            return 2
        return 0

    sample_count = 3 if args.samples is None else args.samples
    interval = 30.0 if args.interval is None else args.interval
    if not 2 <= sample_count <= 60:
        parser.error("--samples 2 ile 60 arasında olmalı.")
    if (not math.isfinite(interval) or not 1.0 <= interval <= 600.0
            or (sample_count - 1) * interval > MAX_PROFILE_SECONDS
            or (args.ember and (sample_count - 1) * interval
                + sample_count * EMBER_TELEMETRY_TIMEOUT_SECONDS > MAX_PROFILE_SECONDS)):
        parser.error("--interval 1-600 saniye olmalı; profil toplamı 600 saniyeyi aşmamalı.")

    snapshots = []
    ember_samples = []
    for index in range(sample_count):
        snapshots.append(sensor.sample())
        if args.ember:
            ember_samples.append(poll_ember_telemetry())
        if index + 1 < sample_count:
            time.sleep(interval)
    profile = profile_summary(args.profile, snapshots)
    if args.ember:
        profile["ember_runtime"] = ember_profile_summary(ember_samples)
    print(json.dumps(profile, ensure_ascii=False, indent=2))
    if all(snapshot.status == "unsupported" for snapshot in snapshots):
        return 3
    if not any(profile["metrics"][key]["valid_samples"]
               for key in ("cpu_percent", "memory_percent")):
        return 2
    if args.ember and profile["ember_runtime"]["status"] != "ok":
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
