# -*- coding: utf-8 -*-
"""Yerel, tek kullanımlık LLM veri gönderim onayı."""
import threading
import time

import pytest

import veri_onay


@pytest.fixture(autouse=True)
def temizle():
    veri_onay.sifirla_test_icin()
    yield
    veri_onay.sifirla_test_icin()


def _onay_baslat(monkeypatch, *, cancel_event=None, body=None, provider="Test API"):
    events, previews, result = [], [], []
    monkeypatch.setattr(veri_onay.CORE, "record_event", events.append)
    cancel_event = cancel_event or threading.Event()
    body = body or {"model": "m", "messages": [{"role": "user", "content": "private prompt"}]}
    worker = threading.Thread(target=lambda: result.append(veri_onay.istek_ve_bekle(
        provider=provider, model="m", endpoint="https://example.test/v1/chat/completions",
        body=body, data_kind="personal", cancel_event=cancel_event,
        notify=lambda preview: previews.append(preview) or True,
    )), daemon=True)
    worker.start()
    son = time.monotonic() + 2
    while not previews and time.monotonic() < son:
        time.sleep(0.005)
    assert previews, "onay önizlemesi yayımlanmadı"
    return worker, events, previews[0], result, cancel_event


def test_onay_tek_kullanimli_icerik_audit_disinda_kalir(monkeypatch):
    worker, events, preview, result, _ = _onay_baslat(monkeypatch)
    assert preview["body"]["messages"][0]["content"] == "private prompt"
    approval_id = preview["id"]
    assert veri_onay.karar_ver(approval_id, approve=True) == {"id": approval_id, "status": "approved"}
    worker.join(1)
    assert not worker.is_alive() and result == [approval_id]
    veri_onay.tamamla(approval_id, status="completed", elapsed_ms=7)
    with pytest.raises(veri_onay.VeriOnayHatasi):
        veri_onay.karar_ver(approval_id, approve=True)
    assert veri_onay._ONAYLAR[approval_id]["body"] is None
    assert [event.event_type for event in events] == [
        "privacy.transmission.pending", "privacy.transmission.approved", "privacy.transmission.finished",
    ]
    assert all("private prompt" not in repr(event.payload) for event in events)


def test_ret_istegi_tuketir_ve_saglayici_gonderimi_yoktur(monkeypatch):
    worker, events, preview, result, _ = _onay_baslat(monkeypatch)
    approval_id = preview["id"]
    veri_onay.karar_ver(approval_id, approve=False)
    worker.join(1)
    assert result == [None]
    assert events[-1].event_type == "privacy.transmission.rejected"
    with pytest.raises(veri_onay.VeriOnayHatasi):
        veri_onay.karar_ver(approval_id, approve=True)


def test_sohbet_iptali_bekleyen_onayi_kapatir(monkeypatch):
    cancel_event = threading.Event()
    worker, events, preview, result, _ = _onay_baslat(monkeypatch, cancel_event=cancel_event)
    cancel_event.set()
    worker.join(1)
    assert not worker.is_alive() and result == [None]
    assert events[-1].payload["status"] == "cancelled"
    with pytest.raises(veri_onay.VeriOnayHatasi):
        veri_onay.karar_ver(preview["id"], approve=True)


def test_onay_suresi_dolunca_gonderim_kapanir(monkeypatch):
    monkeypatch.setattr(veri_onay, "BEKLEME_SANIYE", 0)
    events, previews = [], []
    monkeypatch.setattr(veri_onay.CORE, "record_event", events.append)
    assert veri_onay.istek_ve_bekle(
        provider="Test API", model="m", endpoint="https://example.test/chat/completions",
        body={"model": "m"}, data_kind="sensitive", cancel_event=threading.Event(),
        notify=lambda preview: previews.append(preview) or True,
    ) is None
    assert events[-1].payload["status"] == "expired"
    with pytest.raises(veri_onay.VeriOnayHatasi):
        veri_onay.karar_ver(previews[0]["id"], approve=True)


def test_audit_hatasi_onizleme_ve_gonderimi_durdurur(monkeypatch):
    notified = []

    def audit_hatasi(_):
        raise OSError("disk")

    monkeypatch.setattr(veri_onay.CORE, "record_event", audit_hatasi)
    with pytest.raises(veri_onay.VeriOnayDenetimHatasi):
        veri_onay.istek_ve_bekle(
            provider="Test API", model="m", endpoint="https://example.test/chat/completions",
            body={"model": "m"}, data_kind="personal", cancel_event=threading.Event(),
            notify=lambda preview: notified.append(preview),
        )
    assert notified == []


@pytest.mark.parametrize("endpoint", [
    "https://user:pass@example.test/chat/completions",
    "https://example.test/chat/completions?key=secret",
    "https://example.test/chat/completions#hidden",
    "https://example.test/chat\r\nX-Evil: yes",
])
def test_gizli_url_bileseni_onizlemeyi_engeller(monkeypatch, endpoint):
    monkeypatch.setattr(veri_onay.CORE, "record_event", lambda event: None)
    with pytest.raises(veri_onay.VeriOnayHatasi):
        veri_onay.istek_ve_bekle(
            provider="Test API", model="m", endpoint=endpoint, body={"model": "m"},
            data_kind="personal", cancel_event=threading.Event(), notify=lambda _: True,
        )


def test_govde_onizleme_limiti_asildiginda_kuyruk_acilmaz(monkeypatch):
    monkeypatch.setattr(veri_onay.CORE, "record_event", lambda event: None)
    with pytest.raises(veri_onay.VeriOnayHatasi, match="önizleme sınırını"):
        veri_onay.istek_ve_bekle(
            provider="Test API", model="m", endpoint="https://example.test/chat/completions",
            body={"message": "x" * (veri_onay.MAX_ISTEK_KARAKTER + 1)}, data_kind="personal",
            cancel_event=threading.Event(), notify=lambda _: True,
        )
