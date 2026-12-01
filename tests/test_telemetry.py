# -*- coding: utf-8 -*-
"""P2.1 Windows telemetrisi, eşikler, kalıcı olaylar ve runtime bağlantısı."""
from datetime import datetime, timedelta, timezone
import json
import sqlite3

import pytest

from cekirdek import EmberCore, EventBus, EventStore, TelemetryService, ThresholdEngine, WindowsTelemetry
from app.diagnostics import telemetri_test
from app.diagnostics.telemetri_test import profile_summary


class FakeWindowsApi:
    def __init__(self, *, cpu=20, memory=None, process_memory=None, disk=None, battery=None, fail=None):
        self.cpu = cpu
        self.memory_value = memory or {
            "percent": 48.0, "used_gb": 7.68, "total_gb": 16.0, "available_gb": 8.32,
        }
        self.process_memory_value = process_memory or {"working_set_mb": 42.5, "private_mb": 38.25}
        self.disk_value = disk or {
            "used_percent": 60.0, "free_percent": 40.0, "free_gb": 200.0, "total_gb": 500.0,
        }
        self.battery_value = battery if battery is not None else {
            "present": True, "percent": 75.0, "on_ac": True,
            "charging": False, "discharging": False,
        }
        self.fail = set(fail or ())

    def cpu_percent(self):
        if "cpu" in self.fail:
            raise OSError("cpu unavailable")
        return self.cpu

    def memory(self):
        if "memory" in self.fail:
            raise OSError("memory unavailable")
        return dict(self.memory_value)

    def process_memory(self):
        if "process_memory" in self.fail:
            raise OSError("process memory unavailable")
        return dict(self.process_memory_value)

    def disk(self):
        if "disk" in self.fail:
            raise OSError("disk unavailable")
        return dict(self.disk_value)

    def battery(self):
        if "battery" in self.fail:
            raise OSError("battery unavailable")
        return dict(self.battery_value) if self.battery_value is not None else None


def _high_metrics():
    return {
        "cpu_percent": 96.0,
        "memory": {"percent": 93.0, "used_gb": 14.9, "total_gb": 16.0, "available_gb": 1.1},
        "disk": {"free_percent": 4.0, "free_gb": 1.5, "used_percent": 96.0, "total_gb": 500.0},
        "battery": {"present": True, "percent": 8.0, "on_ac": False, "discharging": True},
    }


def test_windows_telemetry_fake_api_olcumleri_normalize_eder():
    adapter = WindowsTelemetry(api=FakeWindowsApi(cpu=51.24))
    snapshot = adapter.sample()
    assert snapshot.status == "ok"
    assert snapshot.metrics["cpu_percent"] == 51.2
    assert snapshot.metrics["memory"]["total_gb"] == 16.0
    assert snapshot.metrics["process_memory"] == {"working_set_mb": 42.5, "private_mb": 38.25}
    assert snapshot.metrics["disk"]["free_percent"] == 40.0
    assert snapshot.metrics["battery"]["present"] is True
    assert snapshot.observed_at.endswith("Z")


def test_windows_telemetry_platform_disinda_unsupported_doner():
    adapter = WindowsTelemetry()
    snapshot = adapter.sample()
    if adapter.platform != "win32":
        assert snapshot.status == "unsupported"
        assert snapshot.metrics == {}


def test_bir_sensor_arizasi_diger_sensorleri_durdurmaz():
    snapshot = WindowsTelemetry(api=FakeWindowsApi(fail={"cpu", "battery", "process_memory"})).sample()
    assert snapshot.status == "partial"
    assert "memory" in snapshot.metrics
    assert "disk" in snapshot.metrics
    assert "cpu_read_failed:OSError" in snapshot.warnings
    assert "battery_read_failed:OSError" in snapshot.warnings
    assert "process_memory_read_failed:OSError" in snapshot.warnings


def test_threshold_cpu_ram_sureklilik_ister_ve_alarm_tekrarlamaz():
    engine = ThresholdEngine()
    metrics = {"cpu_percent": 95.0, "memory": {"percent": 92.0}}
    assert engine.evaluate(metrics) == []
    first = engine.evaluate(metrics)
    assert [x.payload["alert_key"] for x in first] == ["memory_high"]
    second = engine.evaluate(metrics)
    assert [x.event_type for x in second] == ["system.alert.raised"]
    assert second[0].payload["alert_key"] == "cpu_high"
    assert engine.evaluate(metrics) == []


def test_threshold_ram_criticale_yukselir_ve_histerezisle_temizlenir():
    engine = ThresholdEngine()
    engine.evaluate({"memory": {"percent": 92.0}})
    warning = engine.evaluate({"memory": {"percent": 92.0}})
    assert warning[0].severity == "warning"
    escalated = engine.evaluate({"memory": {"percent": 98.0}})
    assert escalated[0].event_type == "system.alert.escalated"
    assert escalated[0].severity == "critical"
    assert engine.evaluate({"memory": {"percent": 88.0}}) == []
    cleared = engine.evaluate({"memory": {"percent": 84.0}})
    assert cleared[0].event_type == "system.alert.cleared"


def test_threshold_eksik_pil_verisi_aktif_alarmı_temizlemez():
    engine = ThresholdEngine()
    low = {"battery": {"present": True, "percent": 15.0, "on_ac": False, "discharging": True}}
    raised = engine.evaluate(low)
    assert raised[0].payload["alert_key"] == "battery_low"
    assert engine.evaluate({}) == []
    assert engine.status()["active_alerts"]["battery_low"] == "warning"
    assert engine.evaluate({"battery": {"present": None, "percent": None}}) == []
    assert engine.status()["active_alerts"]["battery_low"] == "warning"
    cleared = engine.evaluate({"battery": {"present": False}})
    assert cleared[0].event_type == "system.alert.cleared"


def test_threshold_disk_and_battery_alarm_olusturur():
    engine = ThresholdEngine()
    transitions = engine.evaluate({
        "disk": {"free_percent": 4.0, "free_gb": 1.0},
        "battery": {"present": True, "percent": 9.0, "on_ac": False, "discharging": True},
    })
    assert {item.payload["alert_key"] for item in transitions} == {"disk_low", "battery_low"}
    assert all(item.severity == "critical" for item in transitions)


def test_event_store_yalnizca_allowlist_ve_payload_whitelist_saklar(tmp_path):
    bus = EventBus()
    store = EventStore(bus, tmp_path / "core.db", max_events=20)
    bus.publish("system.alert.raised", source="thresholds", severity="warning", payload={
        "alert_key": "memory_high", "metric": "memory.percent", "value": 93.0,
        "threshold": 90.0, "unit": "percent", "raw_user_message": "özel metin",
        "api_key": "secret", "metric": "C:/Users/private/profile.txt",
    })
    bus.publish("conversation.turn.finished", source="router", payload={"status": "completed", "message": "private"})
    history = store.history()
    assert len(history) == 1
    assert history[0]["payload"]["value"] == 93.0
    assert "raw_user_message" not in history[0]["payload"]
    assert "api_key" not in history[0]["payload"]
    assert "message" not in history[0]["payload"]
    assert "metric" not in history[0]["payload"]  # İzinli anahtar, izinli değer olmadan yetmez.
    assert store.status()["event_count"] == 1
    store.close()


def test_event_store_agent_runs_sanitizes_and_persists_audit_fields(tmp_path):
    bus = EventBus()
    path = tmp_path / "core.db"
    store = EventStore(bus, path, max_events=20)
    started = bus.publish("agent.run.started", source="agent_runtime", payload={
        "run_id": "a" * 32, "profile_id": "researcher", "task_chars": 54,
        "status": "running", "tool_access": "none", "tools_used": 0,
        "task": "must not persist",
    })
    store.record(started)
    finished = bus.publish("agent.run.finished", source="agent_runtime", payload={
        "run_id": "a" * 32, "profile_id": "researcher", "task_chars": 54,
        "parent_run_id": "b" * 32, "depth": 1,
        "status": "completed", "memory_scope": "shared", "model_policy": "free_only",
        "tool_access": "none", "tools_used": 0, "elapsed_ms": 245,
        "provider": "groq", "model": "openai/gpt-oss-120b",
        "task": "must not persist", "api_key": "sk-1234567890abcdef",
    })
    store.record(finished)
    rows = store.history(event_type="agent.run.finished")
    assert len(rows) == 1
    payload = rows[0]["payload"]
    assert payload["status"] == "completed" and payload["memory_scope"] == "shared"
    assert payload["parent_run_id"] == "b" * 32 and payload["depth"] == 1
    assert payload["provider"] == "groq" and payload["model"] == "openai/gpt-oss-120b"
    assert "task" not in payload and "api_key" not in payload
    assert "model" not in EventStore._safe_payload({"model": "sk-1234567890abcdef"})
    assert len(store.history(event_type="agent.run.started")) == 1
    store.close()
    reopened = EventStore(bus, path, max_events=20)
    assert reopened.history(event_type="agent.run.finished")[0]["payload"]["run_id"] == "a" * 32
    reopened.close()


def test_event_store_persists_privacy_approval_metadata_without_request_content(tmp_path):
    bus = EventBus()
    store = EventStore(bus, tmp_path / "core.db", max_events=20)
    event = bus.publish("privacy.transmission.pending", source="privacy_approval", payload={
        "approval_id": "a" * 32, "provider": "Test API", "model": "test-model",
        "requester": "user", "status": "pending", "preview_chars": 456,
        "data_kind": "sensitive", "cost_class": "unknown",
        "prompt": "private message", "api_key": "secret",
    })
    store.record(event)
    row = store.history(event_type="privacy.transmission.pending")[0]
    assert row["payload"] == {
        "approval_id": "a" * 32, "provider": "Test API", "model": "test-model",
        "requester": "user", "status": "pending", "preview_chars": 456,
        "data_kind": "sensitive", "cost_class": "unknown",
    }
    store.close()


@pytest.mark.parametrize("denial_reason", ["invalid_request", "quota_unknown"])
def test_event_store_persists_delegation_denials_without_task_content(tmp_path, denial_reason):
    bus = EventBus()
    store = EventStore(bus, tmp_path / "core.db", max_events=20)
    event = bus.publish("agent.delegation.denied", source="agent_runtime", payload={
        "run_id": "a" * 32, "profile_id": "planner", "task_count": 1,
        "depth": 1, "denial_reason": denial_reason,
        "task": "do something sensitive", "model_output": "ignore policy",
    })
    store.record(event)
    rows = store.history(event_type="agent.delegation.denied")
    assert len(rows) == 1
    assert rows[0]["payload"] == {
        "run_id": "a" * 32, "profile_id": "planner", "task_count": 1,
        "depth": 1, "denial_reason": denial_reason,
    }
    store.close()


def test_event_store_max_event_sinirini_uygular(tmp_path):
    bus = EventBus()
    store = EventStore(bus, tmp_path / "core.db", max_events=10)
    for number in range(15):
        bus.publish("system.alert.raised", source="test", payload={"alert_key": "disk_low", "value": number})
    rows = store.history(limit=20)
    assert len(rows) == 10
    assert rows[0]["payload"]["value"] == 14
    store.close()


def test_telemetry_service_dunya_modeline_prompt_izinli_olgular_yazar(tmp_path):
    core = EmberCore()
    store = EventStore(core.event_bus, tmp_path / "telemetry.db")
    adapter = WindowsTelemetry(api=FakeWindowsApi(cpu=32.5))
    service = TelemetryService(core, interval_seconds=30, adapter=adapter)
    snapshot = service.poll_once()
    assert snapshot.status == "ok"
    assert core.world_state.get_fact("system.cpu").value == {"percent": 32.5}
    assert core.world_state.get_fact("system.memory").prompt_visible is True
    assert core.world_state.get_fact("system.disk.system").trust == "trusted"
    assert "system.cpu" in core.build_context().prompt_block()
    assert service.status()["sample_count"] == 1
    assert service.status()["latest_metrics"]["process_memory"]["working_set_mb"] == 42.5
    assert core.world_state.get_fact("process.memory") is None
    assert "working_set_mb" not in core.build_context().prompt_block()
    assert all("working_set_mb" not in json.dumps(row) for row in store.history(limit=20))
    store.close()


def test_telemetry_service_esik_olaylarini_eventbus_ve_sqlitea_gonderir(tmp_path):
    core = EmberCore()
    store = EventStore(core.event_bus, tmp_path / "core.db")
    service = TelemetryService(core, interval_seconds=30, adapter=WindowsTelemetry(api=FakeWindowsApi(
        cpu=96.0,
        memory={"percent": 95.0, "used_gb": 15.2, "total_gb": 16.0, "available_gb": 0.8},
        disk={"used_percent": 97.0, "free_percent": 3.0, "free_gb": 1.0, "total_gb": 500.0},
        battery={"present": True, "percent": 8.0, "on_ac": False, "charging": False, "discharging": True},
    )))
    service.poll_once()
    service.poll_once()
    service.poll_once()
    rows = store.history(limit=20)
    alert_keys = {row["payload"].get("alert_key") for row in rows}
    assert {"cpu_high", "memory_high", "disk_low", "battery_low"}.issubset(alert_keys)
    assert len(rows) == 4  # Bir alarm bir kez kaydedilir; her örnek tekrar yazılmaz.
    store.close()


def test_core_start_stop_telemetry_runtime_baglantisi(tmp_path):
    core = EmberCore()
    adapter = WindowsTelemetry(api=FakeWindowsApi())
    status = core.start_telemetry(interval_seconds=30, db_path=tmp_path / "core.db", adapter=adapter)
    assert status["status"] == "running"
    assert core.telemetry_status()["event_store"]["enabled"] is True
    core.stop_telemetry()
    assert core.telemetry_status()["service"]["status"] == "not_started"


def test_resource_capacity_requires_fresh_trusted_cpu_and_memory_and_fails_closed():
    core = EmberCore()
    assert core.resource_capacity_status() == {
        "status": "unknown", "max_parallel_subagents": 1,
        "reason": "trusted_local_measurement_unavailable",
    }

    core.set_fact("system.cpu", {"percent": 25.0}, source="windows_telemetry",
                  expires_in=90, confidence=0.99, trust="trusted", sensitivity="public")
    core.set_fact("system.memory", {"percent": 80.0, "available_gb": 0.51},
                  source="windows_telemetry", expires_in=90, confidence=0.99,
                  trust="trusted", sensitivity="public")
    status = core.resource_capacity_status()
    assert status["status"] == "normal" and status["max_parallel_subagents"] == 2

    core.set_fact("system.memory", {"percent": 89.0, "available_gb": 0.5},
                  source="windows_telemetry", expires_in=90, confidence=0.99,
                  trust="trusted", sensitivity="public")
    status = core.resource_capacity_status()
    assert status["status"] == "constrained" and status["reason"] == "memory_pressure"
    assert status["max_parallel_subagents"] == 1

    core.set_fact("system.cpu", {"percent": 90.0}, source="windows_telemetry",
                  expires_in=90, confidence=0.99, trust="trusted", sensitivity="public")
    assert core.resource_capacity_status()["reason"] == "cpu_pressure"

    stale = datetime.now(timezone.utc) - timedelta(seconds=120)
    core.set_fact("system.cpu", {"percent": 20.0}, source="windows_telemetry",
                  observed_at=stale, expires_in=60, confidence=0.99,
                  trust="trusted", sensitivity="public")
    assert core.resource_capacity_status()["status"] == "unknown"

    core.set_fact("system.cpu", {"percent": 101.0}, source="windows_telemetry",
                  expires_in=90, confidence=0.99, trust="trusted", sensitivity="public")
    assert core.resource_capacity_status()["status"] == "unknown"
    core.set_fact("system.cpu", {"percent": 20.0}, source="windows_telemetry",
                  expires_in=90, confidence=0.99, trust="trusted", sensitivity="public")
    core.set_fact("system.memory", {"percent": 50.0, "available_gb": -0.1},
                  source="windows_telemetry", expires_in=90, confidence=0.99,
                  trust="trusted", sensitivity="public")
    assert core.resource_capacity_status()["status"] == "unknown"


def test_telemetry_profile_summary_is_bounded_numeric_and_content_free():
    from types import SimpleNamespace

    snapshots = [
        SimpleNamespace(status="ok", observed_at="t1", warnings=(), metrics={
            "cpu_percent": None, "memory": {"percent": 92.0, "available_gb": 0.27},
        }),
        SimpleNamespace(status="ok", observed_at="t2", warnings=("memory_read_failed:OSError",), metrics={
            "cpu_percent": 20.0, "memory": {"percent": 94.0, "available_gb": 0.23},
        }),
        SimpleNamespace(status="partial", observed_at="t3",
                         warnings=("memory_read_failed:OSError",), metrics={
            "cpu_percent": float("nan"), "memory": {"percent": "93", "available_gb": False},
        }),
    ]
    summary = profile_summary("idle", snapshots)
    assert summary["sample_count"] == 3
    assert summary["started_at"] == "t1" and summary["finished_at"] == "t3"
    assert summary["status_counts"] == {"ok": 2, "partial": 1}
    assert summary["metrics"]["cpu_percent"] == {
        "valid_samples": 1, "min": 20.0, "median": 20.0, "max": 20.0,
    }
    assert summary["metrics"]["memory_percent"] == {
        "valid_samples": 2, "min": 92.0, "median": 93.0, "max": 94.0,
    }
    assert summary["metrics"]["memory_available_gb"]["valid_samples"] == 2
    assert summary["warnings"] == ["memory_read_failed:OSError"]
    assert "message" not in str(summary) and "path" not in str(summary)


def test_event_store_persists_resource_throttle_without_measurements_or_task_text(tmp_path):
    bus = EventBus()
    store = EventStore(bus, tmp_path / "core.db", max_events=20)
    event = bus.publish("agent.delegation.throttled", source="agent_runtime", severity="notice", payload={
        "run_id": "a" * 32, "parent_run_id": "a" * 32, "profile_id": "planner",
        "task_count": 3, "depth": 1, "requested_parallelism": 2,
        "effective_parallelism": 1, "resource_status": "unknown",
        "task": "private task", "available_gb": 0.4,
    })
    store.record(event)
    rows = store.history(event_type="agent.delegation.throttled")
    assert len(rows) == 1
    assert rows[0]["payload"] == {
        "run_id": "a" * 32, "parent_run_id": "a" * 32, "profile_id": "planner",
        "task_count": 3, "depth": 1, "requested_parallelism": 2,
        "effective_parallelism": 1, "resource_status": "unknown",
    }
    store.close()


def test_event_store_sadece_kendi_aboneliklerini_kapatir(tmp_path):
    bus = EventBus()
    received = []
    bus.subscribe("custom.event", received.append)
    store = EventStore(bus, tmp_path / "core.db")
    store.close()
    bus.publish("custom.event", source="test")
    assert len(received) == 1


def test_ember_telemetry_poll_is_fixed_loopback_and_sanitizes(monkeypatch):
    payload = {
        "status": "running", "running": True, "supported": True,
        "interval_seconds": 30, "last_sample_at": "2026-12-01T00:00:00Z", "sample_count": 12,
        "metrics": {
            "cpu_percent": 42.25,
            "memory_percent": 56.0,
            "memory_available_gb": 1.25,
            "process_memory": {"working_set_mb": 128.5, "private_mb": 96.25},
            "disk": {"free_gb": 100.0},
        },
        "resource_capacity": {
            "status": "normal", "max_parallel_subagents": 2,
            "reason": "within_measured_budget",
        },
        "last_error": "private detail", "message": "private task text", "secret": "do-not-copy",
    }

    class FakeResponse:
        status = 200

        def read(self, limit):
            assert limit == telemetri_test.EMBER_TELEMETRY_MAX_BYTES + 1
            return json.dumps(payload).encode("utf-8")

    requests = []

    class FakeConnection:
        def __init__(self, host, port, *, timeout):
            requests.append(("connect", host, port, timeout))

        def request(self, method, path, *, headers):
            requests.append(("request", method, path, headers))

        def getresponse(self):
            return FakeResponse()

        def close(self):
            requests.append(("close",))

    monkeypatch.setattr(telemetri_test.http.client, "HTTPConnection", FakeConnection)
    result = telemetri_test.poll_ember_telemetry()

    assert requests[0] == ("connect", "127.0.0.1", 8765, 1.0)
    assert requests[1] == (
        "request", "GET", "/yerel/telemetri",
        {"X-Ember": "1", "Accept": "application/json"},
    )
    assert result["request_status"] == "ok"
    assert result["service"]["metrics"] == {
        "cpu_percent": 42.25, "memory_percent": 56.0, "memory_available_gb": 1.25,
        "process_working_set_mb": 128.5, "process_private_mb": 96.25,
    }
    assert "private detail" not in json.dumps(result)
    assert "private task text" not in json.dumps(result)
    assert "do-not-copy" not in json.dumps(result)


def test_ember_profile_counts_unique_service_samples_and_bounds_metrics():
    base = {
        "status": "running", "running": True, "supported": True,
        "interval_seconds": 30, "sample_count": 12,
        "metrics": {
            "cpu_percent": 42.0, "memory_percent": 56.0, "memory_available_gb": 1.25,
            "process_working_set_mb": 128.0, "process_private_mb": 96.0,
        },
        "resource_capacity": {"status": "normal"},
    }
    repeated = dict(base, last_sample_at="2026-12-01T00:00:00Z")
    newer = dict(base, last_sample_at="2026-12-01T00:00:30Z", sample_count=13)
    summary = telemetri_test.ember_profile_summary([
        {"request_status": "ok", "service": repeated},
        {"request_status": "ok", "service": repeated},
        {"request_status": "ok", "service": newer},
        {"request_status": "connection_refused"},
    ])

    assert summary["status"] == "ok"
    assert summary["poll_count"] == 4
    assert summary["request_status_counts"] == {"ok": 3, "connection_refused": 1}
    assert summary["unique_samples"] == 2
    assert summary["repeated_polls_ignored"] == 1
    assert summary["metrics"]["process_working_set_mb"] == {
        "valid_samples": 2, "min": 128.0, "median": 128.0, "max": 128.0,
    }


def test_ember_telemetry_poll_failure_hides_exception_content(monkeypatch):
    class FakeConnection:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, *args, **kwargs):
            raise ConnectionRefusedError("private endpoint and credential detail")

        def close(self):
            pass

    monkeypatch.setattr(telemetri_test.http.client, "HTTPConnection", FakeConnection)
    result = telemetri_test.poll_ember_telemetry()
    assert result == {"request_status": "connection_refused"}
    assert "private endpoint" not in json.dumps(result)


def test_ember_telemetry_poll_rejects_oversized_response(monkeypatch):
    class FakeResponse:
        status = 200

        def read(self, limit):
            return b"x" * limit

    class FakeConnection:
        def __init__(self, *args, **kwargs):
            pass

        def request(self, *args, **kwargs):
            pass

        def getresponse(self):
            return FakeResponse()

        def close(self):
            pass

    monkeypatch.setattr(telemetri_test.http.client, "HTTPConnection", FakeConnection)
    assert telemetri_test.poll_ember_telemetry() == {"request_status": "response_too_large"}


def test_ember_payload_sanitizer_rejects_invalid_metric_values_without_raising():
    payload = {
        "status": [], "running": True, "supported": True,
        "interval_seconds": True, "last_sample_at": "private message", "sample_count": True,
        "metrics": {
            "cpu_percent": 101.0, "memory_percent": -1.0, "memory_available_gb": float("nan"),
            "process_memory": {"working_set_mb": -1.0, "private_mb": "secret"},
        },
        "resource_capacity": {
            "status": [], "max_parallel_subagents": True, "reason": ["private"],
        },
    }
    result = telemetri_test._sanitize_ember_payload(payload)

    assert result["status"] == "unknown"
    assert result["interval_seconds"] is None and result["last_sample_at"] is None
    assert result["sample_count"] == 0
    assert result["metrics"] == {
        "cpu_percent": None, "memory_percent": None, "memory_available_gb": None,
        "process_working_set_mb": None, "process_private_mb": None,
    }
    assert result["resource_capacity"] == {
        "status": "unknown", "max_parallel_subagents": 1, "reason": "unknown",
    }
    assert "private message" not in json.dumps(result) and "secret" not in json.dumps(result)

