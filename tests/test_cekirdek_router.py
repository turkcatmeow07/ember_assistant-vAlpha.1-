# -*- coding: utf-8 -*-
"""CoreContext/EventBus'in gerçek router turuna bağlandığını doğrula."""
import router
from cekirdek import CORE


def test_router_turu_core_olaylarini_yayinlar_ve_dunya_baglamini_prompta_ekler(monkeypatch):
    monkeypatch.setenv("EMBER_DENETIM", "0")
    CORE.world_state.set_fact(
        "test.runtime.marker", "known", source="test_fixture",
        trust="trusted", sensitivity="public", prompt_visible=True,
    )
    olaylar = []
    abonelik = CORE.event_bus.subscribe("conversation.turn.*", olaylar.append)
    captured = {}

    def fake_akis(mesaj, onceki, sistem, dur, sinif, max_token, arac):
        captured["system"] = sistem
        yield "Core bağlı."

    monkeypatch.setattr(router, "akis", fake_akis)
    try:
        cevap = "".join(router.akis_denetimli("Merhaba", [], arac=False))
    finally:
        CORE.event_bus.unsubscribe(abonelik)
        CORE.world_state.remove_fact("test.runtime.marker")

    assert cevap == "Core bağlı."
    assert "DÜNYA MODELİ — DOĞRULANMIŞ DURUM VERİLERİ" in captured["system"]
    assert '"key":"test.runtime.marker"' in captured["system"]
    assert [event.event_type for event in olaylar] == [
        "conversation.turn.started", "conversation.turn.finished"
    ]
    assert olaylar[0].payload["turn_id"] == olaylar[1].payload["turn_id"]
    assert olaylar[1].payload["status"] == "completed"
    assert router.SON["core_turn_status"] == "completed"
