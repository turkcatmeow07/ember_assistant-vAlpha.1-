# -*- coding: utf-8 -*-
"""P2.2 bildirim politikası ve kalıcı bildirim merkezi testleri."""
from datetime import datetime, timedelta, timezone

import pytest

from cekirdek import EventBus, NotificationCenter, NotificationPolicy, NotificationPolicyError
from cekirdek import ReminderService
from ember_depo import EmberDepo


def _alert(bus, event_type="system.alert.raised", *, key="memory_high", severity="warning", value=93.0):
    return bus.publish(
        event_type, source="telemetry_thresholds", severity=severity,
        payload={"alert_key": key, "metric": "memory.percent", "value": value,
                 "threshold": 90.0, "unit": "percent", "level": severity},
    )


def test_yuksek_oncelikli_uyari_kuyruga_girer_ve_tekrar_tekilleştirilir(tmp_path):
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db")
    _alert(bus)
    _alert(bus, value=94.0)
    data = center.list_notifications()
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["title"] == "Bellek kullanımı yüksek"
    assert item["occurrences"] == 2
    assert item["status"] == "unread"
    assert "94" in item["message"]
    center.close()


def test_escalation_criticale_yukseltir_ve_sessiz_saati_asar(tmp_path):
    bus = EventBus()
    now = datetime.now().astimezone().replace(second=0, microsecond=0)
    quiet_start = (now - timedelta(minutes=2)).strftime("%H:%M")
    quiet_end = (now + timedelta(minutes=5)).strftime("%H:%M")
    center = NotificationCenter(bus, tmp_path / "core.db", clock=lambda: now)
    center.update_settings({"quiet_hours_enabled": True, "quiet_start": quiet_start, "quiet_end": quiet_end})
    _alert(bus)
    first = center.list_notifications()["items"][0]
    assert first["deferred"] is True

    _alert(bus, "system.alert.escalated", severity="critical", value=98.0)
    item = center.list_notifications()["items"][0]
    assert item["severity"] == "critical"
    assert item["status"] == "unread"
    assert item["deferred"] is False
    assert item["occurrences"] == 2
    center.close()


def test_sessiz_saat_gece_yarisini_asarken_bitis_zamani_dogru_hesaplanir():
    now = datetime.now().astimezone().replace(second=0, microsecond=0)
    start = (now - timedelta(minutes=2)).strftime("%H:%M")
    end = (now + timedelta(minutes=5)).strftime("%H:%M")
    settings = {**NotificationPolicy.DEFAULTS, "quiet_hours_enabled": True,
                "quiet_start": start, "quiet_end": end}
    result = NotificationPolicy.quiet_until(now, settings)
    assert result is not None
    assert result > now.astimezone(timezone.utc)
    assert result <= (now + timedelta(minutes=6)).astimezone(timezone.utc)


def test_sensör_hatalari_cooldown_suresince_bastirilir(tmp_path):
    bus = EventBus()
    now = datetime.now(timezone.utc)
    center = NotificationCenter(bus, tmp_path / "core.db", clock=lambda: now)
    for _ in range(4):
        bus.publish("system.sensor.failed", source="windows_telemetry", severity="warning",
                    payload={"sensor": "cpu", "error_type": "OSError"})
    data = center.list_notifications()
    assert len(data["items"]) == 1
    assert data["items"][0]["occurrences"] == 4
    assert data["items"][0]["title"] == "CPU sensörüne erişilemedi"
    center.close()


def test_sensor_cooldown_sonrasi_yeni_bildirim_uretilir(tmp_path):
    bus = EventBus()
    clock = [datetime.now(timezone.utc)]
    center = NotificationCenter(bus, tmp_path / "core.db", clock=lambda: clock[0])
    center.update_settings({"sensor_cooldown_minutes": 5})
    publish = lambda: bus.publish("system.sensor.failed", source="windows_telemetry", severity="warning",
                                  payload={"sensor": "disk", "error_type": "OSError"})
    publish()
    clock[0] += timedelta(minutes=6)
    publish()
    data = center.list_notifications(limit=20)
    assert len(data["items"]) == 2
    center.close()


def test_alarm_temizlenince_aktif_bildirim_cozuldu_olur(tmp_path):
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db")
    _alert(bus)
    bus.publish("system.alert.cleared", source="telemetry_thresholds", severity="info",
                payload={"alert_key": "memory_high"})
    item = center.list_notifications()["items"][0]
    assert item["status"] == "resolved"
    assert item["resolved_at"] is not None
    assert center.status()["active_count"] == 0
    center.close()


def test_cozulme_bildirimi_kullanici_tercihiyle_acilir(tmp_path):
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db")
    center.update_settings({"notify_recovery": True})
    _alert(bus)
    bus.publish("system.alert.cleared", source="telemetry_thresholds", severity="info",
                payload={"alert_key": "memory_high"})
    items = center.list_notifications(limit=10)["items"]
    assert len(items) == 2
    assert items[0]["category"] == "system_recovery"
    assert items[0]["status"] == "unread"
    assert items[1]["status"] == "resolved"
    center.close()


def test_okundu_kapat_ve_toplu_okundu_durumlari_persist_edilir(tmp_path):
    path = tmp_path / "core.db"
    bus = EventBus()
    center = NotificationCenter(bus, path)
    _alert(bus)
    second = bus.publish("system.telemetry.unsupported", source="telemetry_service", severity="notice",
                         payload={"platform": "linux", "reason": "platform_not_windows"})
    items = center.list_notifications(limit=10)["items"]
    warning_id = next(item["id"] for item in items if item["category"] == "system_alert")
    info_id = next(item["id"] for item in items if item["category"] == "sensor_health")
    assert center.mark_read(warning_id) == 1
    assert center.dismiss(info_id) is True
    assert center.mark_read(all_unread=True) == 0
    center.close()

    reopened = NotificationCenter(EventBus(), path)
    states = {item["id"]: item["status"] for item in reopened.list_notifications(limit=10)["items"]}
    assert states[warning_id] == "read"
    assert states[info_id] == "dismissed"
    reopened.close()


def test_bildirimler_devre_disi_iken_yeni_kayit_olusturulmaz(tmp_path):
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db")
    center.update_settings({"enabled": False})
    _alert(bus)
    assert center.list_notifications()["items"] == []
    center.close()


def test_ayarlar_dogrulanir_ve_bilinmeyen_alan_reddedilir(tmp_path):
    center = NotificationCenter(EventBus(), tmp_path / "core.db")
    with pytest.raises(NotificationPolicyError):
        center.update_settings({"quiet_start": "akşam"})
    with pytest.raises(NotificationPolicyError):
        center.update_settings({"quiet_hours_enabled": True, "quiet_start": "22:00", "quiet_end": "22:00"})
    with pytest.raises(NotificationPolicyError):
        center.update_settings({"arbitrary_command": "delete files"})
    center.close()


def test_event_payloadindaki_bilinmeyen_metni_bildirim_icerigine_koymaz(tmp_path):
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db")
    bus.publish("system.sensor.failed", source="windows_telemetry", severity="warning",
                payload={"sensor": "cpu", "error_type": "ÖZEL_KULLANICI_VERİSİ"})
    item = center.list_notifications()["items"][0]
    assert "ÖZEL_KULLANICI_VERİSİ" not in item["message"]
    assert item["message"] == "Ölçüm alınamadı."
    center.close()


def test_okunmus_uyari_kritik_yukselmede_yeniden_dikkat_ister(tmp_path):
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db")
    _alert(bus)
    item = center.list_notifications()["items"][0]
    center.mark_read(item["id"])
    _alert(bus, "system.alert.escalated", severity="critical", value=98.0)
    updated = center.list_notifications()["items"][0]
    assert updated["status"] == "unread"
    assert updated["read_at"] is None
    assert updated["severity"] == "critical"
    center.close()


def test_bildirim_gecmisi_kullanici_tarafindan_sinirlanabilir(tmp_path):
    bus = EventBus()
    clock = [datetime.now(timezone.utc)]
    center = NotificationCenter(bus, tmp_path / "core.db", clock=lambda: clock[0])
    center.update_settings({"max_items": 20, "sensor_cooldown_minutes": 5})
    sensors = ("cpu", "memory", "disk", "battery", "all", "telemetry_service")
    for index in range(25):
        clock[0] += timedelta(minutes=6)
        bus.publish("system.sensor.failed", source="windows_telemetry", severity="warning",
                    payload={"sensor": sensors[index % len(sensors)], "error_type": "OSError"})
    assert len(center.list_notifications(limit=50)["items"]) == 20
    center.close()


def test_ember_core_bildirim_merkezi_yasam_dongusu(tmp_path):
    from cekirdek import EmberCore
    core = EmberCore()
    status = core.start_notifications(db_path=tmp_path / "core.db")
    assert status["enabled"] is True
    core.event_bus.publish("system.telemetry.unsupported", source="telemetry_service", severity="notice",
                           payload={"platform": "linux", "reason": "platform_not_windows"})
    assert core.notification_list()["unread_count"] == 1
    core.stop_telemetry()
    assert core.notification_status()["enabled"] is False


def test_due_reminder_tek_sefer_yalnizca_yerel_bildirim_kuyruguna_girer(tmp_path):
    now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    store = EmberDepo(tmp_path / "tasks.db")
    store.hatirlatici_ekle("Arşivlenmiş raporu gözden geçir", now - timedelta(minutes=1))
    store.hatirlatici_ekle("Gelecek rapor", now + timedelta(minutes=5))
    bus = EventBus()
    center = NotificationCenter(bus, tmp_path / "core.db", clock=lambda: now)
    service = ReminderService(store, center.deliver_reminder, clock=lambda: now)

    assert service.tick() == 1
    assert service.tick() == 0
    reminders = store.hatirlaticilari_listele()
    sent = next(item for item in reminders if item["baslik"].startswith("Arşivlenmiş"))
    future = next(item for item in reminders if item["baslik"] == "Gelecek rapor")
    assert sent["durum"] == "gonderildi"
    assert future["durum"] == "bekliyor"
    items = center.list_notifications()["items"]
    assert len(items) == 1
    assert items[0]["category"] == "reminder"
    assert items[0]["message"] == "Arşivlenmiş raporu gözden geçir"
    center.close()


def test_reminder_delivery_failure_keeps_record_pending_for_retry(tmp_path):
    now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    store = EmberDepo(tmp_path / "tasks.db")
    store.hatirlatici_ekle("Tekrar dene", now - timedelta(minutes=1))
    attempts = []

    def deliver(reminder_id, title):
        attempts.append((reminder_id, title))
        if len(attempts) == 1:
            raise OSError("private provider detail")
        return True

    service = ReminderService(store, deliver, clock=lambda: now)
    assert service.tick() == 0
    assert store.bekleyen_hatirlaticilar(simdi=now)
    assert service.status()["last_error"] == "OSError"
    assert service.tick() == 1
    assert store.hatirlaticilari_listele()[0]["durum"] == "gonderildi"
    assert service.status()["last_error"] is None


def test_reminder_service_bounds_interval_and_batch(tmp_path):
    store = EmberDepo(tmp_path / "tasks.db")
    with pytest.raises(ValueError):
        ReminderService(store, lambda *_: True, interval_seconds=1)
    with pytest.raises(ValueError):
        ReminderService(store, lambda *_: True, batch_size=51)


def test_reminder_service_does_not_process_more_than_one_bounded_batch(tmp_path):
    now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    store = EmberDepo(tmp_path / "tasks.db")
    for index in range(21):
        store.hatirlatici_ekle(f"Hatırlatıcı {index}", now - timedelta(minutes=1))
    delivered = []
    service = ReminderService(store, lambda reminder_id, title: delivered.append(reminder_id) or True,
                              batch_size=20, clock=lambda: now)

    assert service.tick() == 20
    assert len(store.bekleyen_hatirlaticilar(simdi=now)) == 1
    assert service.tick() == 1
    assert len(delivered) == 21


def test_notifications_disabled_keeps_due_reminder_pending(tmp_path):
    now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    store = EmberDepo(tmp_path / "tasks.db")
    store.hatirlatici_ekle("Sonra bildir", now - timedelta(minutes=1))
    center = NotificationCenter(EventBus(), tmp_path / "core.db", clock=lambda: now)
    center.update_settings({"enabled": False})
    service = ReminderService(store, center.deliver_reminder, clock=lambda: now)

    assert service.tick() == 0
    assert store.bekleyen_hatirlaticilar(simdi=now)
    center.update_settings({"enabled": True})
    assert service.tick() == 1
    assert len(center.list_notifications()["items"]) == 1
    center.close()


def test_core_reminder_worker_baslar_ve_kapanista_durdurulur(tmp_path):
    from cekirdek import EmberCore

    core = EmberCore()
    status = core.start_reminders(db_path=tmp_path / "core.db", task_db_path=tmp_path / "tasks.db")
    assert status["running"] is True
    assert status["interval_seconds"] == 30
    core.stop_telemetry()
    assert core.reminder_status()["running"] is False
