import threading
import time
from datetime import timedelta

import pytest

import agent_onay
import agent_profilleri
from araclar import kayit
from cekirdek.event_bus import EventBus
from cekirdek.event_store import EventStore


@pytest.fixture
def onay_kur(monkeypatch, tmp_path):
    eski = dict(kayit.ARACLAR)
    kayit.ARACLAR.clear()
    agent_onay.sifirla_test_icin()
    monkeypatch.setattr(agent_profilleri, "DEPO", agent_profilleri.AgentProfilDeposu(tmp_path / "agent_profiles.json"))
    agent_profilleri.DEPO.kaydet({
        "id": "researcher", "name": "Araştırmacı", "instructions": "Öneri oluştur.",
        "approval_tools": ["dis_islem"],
    })
    olaylar = []
    monkeypatch.setattr(agent_onay.CORE, "record_event", olaylar.append)
    calisanlar = []

    def runner(text, iptal_olayi):
        calisanlar.append(text)
        if iptal_olayi.wait(0.2):
            raise agent_onay.AraçİptalEdildi()
        return "işlem tamamlandı"

    kayit.kaydet(kayit.Arac(
        ad="dis_islem", aciklama="Kontrollü dış işlem", kaynak="test",
        risk=kayit.ONAY,
        parametreler={"type": "object", "properties": {"text": {"type": "string", "maxLength": 80}},
                      "required": ["text"], "additionalProperties": False},
        islev=lambda **kwargs: "model çağrısı kapalı", onayli_islev=runner,
    ))
    yield olaylar, calisanlar
    agent_onay.sifirla_test_icin()
    kayit.ARACLAR.clear()
    kayit.ARACLAR.update(eski)


def test_exact_preview_is_executed_once_and_audited_without_args(onay_kur):
    events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "kullanıcı görür"}, profile_id="researcher")
    assert proposal["status"] == "pending"
    assert proposal["args"] == {"text": "kullanıcı görür"}
    assert agent_onay.listele()[0]["id"] == proposal["id"]

    result = agent_onay.karar_ver(proposal["id"], approve=True)
    assert result["status"] == "completed"
    assert result["result"] == "işlem tamamlandı"
    assert calls == ["kullanıcı görür"]
    assert [event.event_type for event in events] == [
        "agent.approval.pending", "agent.approval.approved", "agent.approval.finished",
    ]
    assert all("text" not in event.payload for event in events)
    with pytest.raises(agent_onay.OnayHatasi):
        agent_onay.karar_ver(proposal["id"], approve=True)


def test_rejection_never_calls_tool_and_decision_is_one_shot(onay_kur):
    events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "işlem"}, profile_id="researcher")
    assert agent_onay.karar_ver(proposal["id"], approve=False)["status"] == "rejected"
    assert calls == []
    assert events[-1].payload["status"] == "rejected"


def test_proposal_rejects_unregistered_or_malformed_arguments(onay_kur):
    with pytest.raises(agent_onay.OnayHatasi):
        agent_onay.istek_olustur("yok", {}, profile_id="researcher")
    with pytest.raises(agent_onay.OnayHatasi):
        agent_onay.istek_olustur("dis_islem", {"text": "x", "extra": 1}, profile_id="researcher")
    assert agent_onay.bekleyen_sayisi() == 0


def test_proposal_requires_explicit_profile_allowlist_and_audits_denial(onay_kur):
    events, calls = onay_kur
    closed = agent_profilleri.DEPO.kaydet({
        "id": "closed", "name": "Kapalı", "instructions": "Yanıtla.",
    })
    with pytest.raises(agent_onay.OnayHatasi, match="profili bu aracı"):
        agent_onay.istek_olustur("dis_islem", {"text": "işlem"}, profile_id=closed["id"])
    assert agent_onay.listele() == [] and calls == []
    assert events[-1].event_type == "agent.approval.denied"
    assert events[-1].payload["profile_id"] == closed["id"]
    assert "text" not in events[-1].payload


def test_profile_private_memory_write_requires_approval_and_is_reversible(onay_kur, monkeypatch, tmp_path):
    from app import agent_hafiza
    from araclar import agent_hafiza_onay

    monkeypatch.setattr(agent_hafiza.kisisel_hafiza, "hafiza_dizini", lambda: tmp_path / "EMBER_Hafiza")
    profile = agent_profilleri.DEPO.kaydet({
        "id": "memory-agent", "name": "Araştırmacı", "instructions": "Gerekirse not öner.",
        "approval_tools": ["agent_not_ekle"], "memory_scope": "agent",
    })
    agent_hafiza_onay.kaydet()
    direct = kayit.calistir("agent_not_ekle", {"profile_id": profile["id"], "text": "DGS çalışma planı"})
    assert "onay ekranı olmadan" in direct
    assert agent_hafiza.listele(profile["id"]) == []

    proposal = agent_onay.istek_olustur(
        "agent_not_ekle", {"profile_id": profile["id"], "text": "DGS çalışma planı"},
        profile_id=profile["id"],
    )
    assert proposal["status"] == "pending"
    assert proposal["args"]["text"] == "DGS çalışma planı"
    agent_izin = __import__("agent_izin")
    assert agent_izin.izinli_araclar(profile, ("agent_not_ekle",)) == ("agent_not_ekle",)
    result = agent_onay.karar_ver(proposal["id"], approve=True)
    assert result["status"] == "completed"
    notes = agent_hafiza.listele(profile["id"])
    assert len(notes) == 1 and notes[0]["text"] == "DGS çalışma planı"
    assert agent_hafiza.not_sil(profile["id"], notes[0]["id"])
    assert agent_hafiza.listele(profile["id"]) == []


def test_agent_private_memory_runner_honors_cancel_event(onay_kur, monkeypatch, tmp_path):
    from app import agent_hafiza
    from araclar import agent_hafiza_onay

    monkeypatch.setattr(agent_hafiza.kisisel_hafiza, "hafiza_dizini", lambda: tmp_path / "EMBER_Hafiza")
    agent_hafiza_onay.kaydet()
    cancelled = threading.Event()
    cancelled.set()
    with pytest.raises(RuntimeError, match="iptal edildi"):
        agent_hafiza_onay._ekle("researcher", "DGS planı", iptal_olayi=cancelled)
    assert agent_hafiza.listele("researcher") == []


def test_agent_proposal_cannot_target_another_profiles_private_memory(onay_kur):
    agent_profilleri.DEPO.kaydet({
        "id": "other-agent", "name": "Diğer", "instructions": "Yanıtla.",
        "approval_tools": ["dis_islem"],
    })
    with pytest.raises(agent_onay.OnayHatasi, match="yalnızca kendi profiline"):
        agent_onay.istek_olustur(
            "dis_islem", {"profile_id": "other-agent", "text": "işlem"},
            profile_id="researcher",
        )
def test_approval_rechecks_profile_after_proposal(onay_kur):
    events, calls = onay_kur
    profile = agent_profilleri.DEPO.listele()[0]
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "still pending"}, profile_id=profile["id"])
    agent_profilleri.DEPO.kaydet({**profile, "enabled": False})
    with pytest.raises(agent_onay.OnayHatasi, match="profili kapandı veya izni değişti"):
        agent_onay.karar_ver(proposal["id"], approve=True)
    assert agent_onay.listele() == [] and calls == []
    assert [event.event_type for event in events[-2:]] == [
        "agent.approval.denied", "agent.approval.finished",
    ]


def test_pending_cancellation_prevents_execution(onay_kur):
    _events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "işlem"}, profile_id="researcher")
    assert agent_onay.iptal_et(proposal["id"])["status"] == "cancelled"
    with pytest.raises(agent_onay.OnayHatasi):
        agent_onay.karar_ver(proposal["id"], approve=True)
    assert calls == []


def test_tool_replacement_after_preview_invalidates_approval(onay_kur):
    _events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "previewed"}, profile_id="researcher")
    kayit.kaydet(kayit.Arac(
        ad="dis_islem", aciklama="Kontrollü dış işlem", kaynak="test", risk=kayit.ONAY,
        parametreler={"type": "object", "properties": {"text": {"type": "string", "maxLength": 80}},
                      "required": ["text"], "additionalProperties": False},
        islev=lambda **kwargs: "kapalı",
        onayli_islev=lambda text, iptal_olayi: calls.append("replacement"),
    ))
    with pytest.raises(agent_onay.OnayHatasi, match="Araç tanımı değişti"):
        agent_onay.karar_ver(proposal["id"], approve=True)
    assert calls == []


def test_running_cancellation_reaches_cooperative_tool(onay_kur):
    _events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "uzun"}, profile_id="researcher")
    result = []
    worker = threading.Thread(target=lambda: result.append(agent_onay.karar_ver(proposal["id"], approve=True)))
    worker.start()
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        with agent_onay._KILIT:
            status = agent_onay._ISLEMLER[proposal["id"]]["status"]
        if status == "running":
            break
        time.sleep(0.005)
    assert agent_onay.iptal_et(proposal["id"])["cancel_requested"] is True
    worker.join(timeout=1)
    assert not worker.is_alive()
    assert result[0]["status"] == "cancelled"
    assert calls == ["uzun"]


def test_profile_delete_requests_running_action_cancellation(onay_kur):
    _events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "stop on profile delete"},
                                       profile_id="researcher")
    result = []
    worker = threading.Thread(target=lambda: result.append(agent_onay.karar_ver(proposal["id"], approve=True)))
    worker.start()
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        with agent_onay._KILIT:
            status = agent_onay._ISLEMLER[proposal["id"]]["status"]
        if status == "running":
            break
        time.sleep(0.005)
    with pytest.raises(agent_onay.OnayHatasi, match="bitince agent profilini yeniden silin"):
        agent_onay.iptal_profil("researcher")
    worker.join(timeout=1)
    assert not worker.is_alive()
    assert result[0]["status"] == "cancelled"
    assert calls == ["stop on profile delete"]


def test_audit_failure_fails_closed_before_proposal_and_execution(onay_kur, monkeypatch):
    _events, calls = onay_kur
    monkeypatch.setattr(agent_onay.CORE, "record_event", lambda _event: (_ for _ in ()).throw(OSError("db down")))
    with pytest.raises(OSError):
        agent_onay.istek_olustur("dis_islem", {"text": "işlem"}, profile_id="researcher")
    assert agent_onay.listele() == []
    assert calls == []


def test_approval_expiry_removes_pending_item_and_is_audited(onay_kur, monkeypatch):
    events, _calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "expire"}, profile_id="researcher")
    now = agent_onay._simdi()
    monkeypatch.setattr(agent_onay, "_simdi", lambda: now + timedelta(seconds=agent_onay.BEKLEME_SANIYE + 1))
    assert agent_onay.listele() == []
    assert events[-1].payload["status"] == "expired"
    with pytest.raises(agent_onay.OnayHatasi):
        agent_onay.karar_ver(proposal["id"], approve=True)


def test_timeout_signals_cooperative_runner_and_records_timed_out(onay_kur, monkeypatch):
    events, calls = onay_kur
    monkeypatch.setattr(agent_onay.arac_kaydi, "ARAC_SURESI", 0.01)
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "timeout"}, profile_id="researcher")
    result = agent_onay.karar_ver(proposal["id"], approve=True)
    assert result["status"] == "timed_out"
    assert calls == ["timeout"]
    assert events[-1].payload["status"] == "timed_out"


def test_approval_audit_failure_never_starts_tool(onay_kur, monkeypatch):
    _events, calls = onay_kur
    proposal = agent_onay.istek_olustur("dis_islem", {"text": "no-run"}, profile_id="researcher")
    monkeypatch.setattr(agent_onay.CORE, "record_event", lambda _event: (_ for _ in ()).throw(OSError("db down")))
    with pytest.raises(OSError):
        agent_onay.karar_ver(proposal["id"], approve=True)
    assert calls == []
    with agent_onay._KILIT:
        assert agent_onay._ISLEMLER[proposal["id"]]["status"] == "pending"


def test_approval_audit_persists_allowlisted_metadata_only(onay_kur, monkeypatch, tmp_path):
    _events, _calls = onay_kur
    store = EventStore(EventBus(), tmp_path / "core.db")
    monkeypatch.setattr(agent_onay.CORE, "record_event", store.record)
    try:
        proposal = agent_onay.istek_olustur("dis_islem", {"text": "gizli görev metni"}, profile_id="researcher")
        agent_onay.karar_ver(proposal["id"], approve=False)
        saved = store.history(limit=10)
        assert [x["event_type"] for x in saved] == [
            "agent.approval.finished", "agent.approval.pending",
        ]
        serialized = str(saved)
        assert "gizli görev metni" not in serialized
        assert "approval_id" in serialized and "tool_id" in serialized
    finally:
        store.close()
