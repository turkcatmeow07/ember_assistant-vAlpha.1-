# -*- coding: utf-8 -*-
"""Arayüz sunucusunun combo ve günlük uçları (ses ve pencere açılmaz):  python -m pytest test_arayuz_api.py"""
import http.client
import importlib.machinery
import importlib.util
import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KLASOR = os.path.join(PROJE_KOKU, "app")
sys.path.insert(0, KLASOR)
import apiler  # noqa: E402
import combo  # noqa: E402
import router  # noqa: E402
import remote_access  # noqa: E402
import ses_kayit  # noqa: E402
import agent_profilleri  # noqa: E402
import agent_calistir  # noqa: E402
import agent_etkinlik  # noqa: E402
import agent_onay  # noqa: E402
import agent_hafiza  # noqa: E402
import veri_onay  # noqa: E402
import kota_defteri  # noqa: E402
from araclar import kayit as araclar_kayit  # noqa: E402

ADRES = "https://api.groq.com/openai/v1/chat/completions"


def _arayuz_yukle():
    """ember_arayuz.pyw içe aktarılırken stdout'u günlüğe yönlendirir; pytest'in akışını geri koy."""
    eski = sys.stdout, sys.stderr
    eski_dizin = os.getcwd()
    try:
        yukleyici = importlib.machinery.SourceFileLoader("ember_arayuz", os.path.join(KLASOR, "ember_arayuz.pyw"))
        spec = importlib.util.spec_from_loader("ember_arayuz", yukleyici)
        mod = importlib.util.module_from_spec(spec)
        yukleyici.exec_module(mod)
        sys.modules["ember_arayuz"] = mod
        return mod
    finally:
        sys.stdout, sys.stderr = eski
        os.chdir(eski_dizin)


@pytest.fixture
def sunucu(tmp_path, monkeypatch):
    monkeypatch.setattr(apiler, "DOSYA", tmp_path / "data" / "apiler.json")
    monkeypatch.setattr(apiler, "GENEL_VERI_AYARI", tmp_path / "data" / "veri_ayari.json")
    monkeypatch.setattr(combo, "DOSYA", tmp_path / "data" / "combolar.json")
    monkeypatch.setattr(remote_access, "CONFIG_PATH", tmp_path / "data" / "remote_access.json")
    monkeypatch.setattr(ses_kayit, "DB", tmp_path / "data" / "ses_transcripts.db")
    monkeypatch.setattr(agent_profilleri, "DEPO", agent_profilleri.AgentProfilDeposu(tmp_path / "data" / "agent_profiles.json"))
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    router.GUNLUK.clear()
    combo.SAYAC.clear()
    agent_etkinlik.temizle()
    veri_onay.sifirla_test_icin()
    kota_defteri.sifirla_test_icin()
    mod = _arayuz_yukle()
    mod.CORE.stop_telemetry()
    mod.CORE.start_notifications(db_path=tmp_path / "data" / "core.db")
    s = ThreadingHTTPServer(("127.0.0.1", 0), mod.H)
    monkeypatch.setattr(mod, "PORT", s.server_address[1])
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1]
    s.shutdown()
    mod.CORE.stop_telemetry()


def _istek(port, yontem, yol, nesne=None, ember=True, extra_headers=None):
    baglanti = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    basliklar = {"Content-Type": "application/json"}
    if ember:
        basliklar["X-Ember"] = "1"
    if extra_headers:
        basliklar.update(extra_headers)
    baglanti.request(yontem, yol, body=json.dumps(nesne) if nesne is not None else None, headers=basliklar)
    y = baglanti.getresponse()
    veri = json.loads(y.read() or b"{}")
    baglanti.close()
    return y.status, veri


def _api(ad, **ek):
    return apiler.ekle({"ad": ad, "adres": ADRES, "model": "m", "anahtar": "k" * 20, **ek}, dene=False)


def test_kisisel_veri_ayari_ve_saglayici_sinifi_yalniz_yerelde_yonetilir(sunucu):
    assert _istek(sunucu, "GET", "/apiler", ember=False)[0] == 403
    assert _istek(sunucu, "GET", "/apiler")[1]["kisisel_veri_modu"] == "blocked"
    assert _istek(sunucu, "POST", "/apiler/veri_ayari", {"kisisel_veri_modu": "yanlis"})[0] == 400
    kod, data = _istek(sunucu, "POST", "/apiler/veri_ayari", {"kisisel_veri_modu": "always_allow"})
    assert kod == 200 and data["kisisel_veri_modu"] == "always_allow"

    a = _api("gizlilik", veri_sinifi="dogrulanmis_gizli", kisisel_veri_modu="needs_approval")
    gorunum = next(x for x in _istek(sunucu, "GET", "/apiler")[1]["apiler"] if x["id"] == a["id"])
    assert gorunum["veri_sinifi"] == "dogrulanmis_gizli"
    assert gorunum["kisisel_veri_modu"] == "needs_approval"
    assert _istek(sunucu, "POST", "/apiler/veri_ayari", {"kisisel_veri_modu": "blocked"}, ember=False)[0] == 403


def test_api_gorunumu_kota_sayaclarini_gosterir_kotayi_tahmin_etmez(sunucu):
    provider = _api("kota gözlemi")
    token = kota_defteri.istek_baslat(provider["id"], provider["ad"])
    assert token
    _, data = _istek(sunucu, "GET", "/apiler")
    view = next(x for x in data["apiler"] if x["id"] == provider["id"])["kota"]
    assert view["istek_dakika"] == 1 and view["etkin"] == 1
    assert view["kalan"] is None and view["kota_kaynagi"] == "bilinmiyor"
    kota_defteri.istek_bitir(token, 429)
    view = next(x for x in _istek(sunucu, "GET", "/apiler")[1]["apiler"]
                if x["id"] == provider["id"])["kota"]
    assert view["429_saat"] == 1 and view["etkin"] == 0


def test_x_ember_basligi_olmadan_combo_ve_gunluk_kapali(sunucu):
    for yol in ("/combolar", "/gunluk"):
        assert _istek(sunucu, "GET", yol, ember=False)[0] == 403
    assert _istek(sunucu, "POST", "/combolar/ekle", {"ad": "x"}, ember=False)[0] == 403


def test_agent_profiles_local_crud_and_schema_validation(sunucu):
    assert _istek(sunucu, "GET", "/agent-profilleri", ember=False)[0] == 403
    assert _istek(sunucu, "GET", "/agent-etkinlikleri", ember=False)[0] == 403
    assert _istek(sunucu, "GET", "/agent-yetki-durumu", ember=False)[0] == 403
    code, data = _istek(sunucu, "GET", "/agent-profilleri")
    assert code == 200 and data["profiles"] == []

    profile = {"name": "Araştırmacı", "instructions": "İstenen konuyu incele.",
               "approval_tools": ["send_email"]}
    code, data = _istek(sunucu, "POST", "/agent-profilleri/kaydet", {"profile": profile})
    assert code == 200 and data["tamam"]
    profile_id = data["profile"]["id"]
    code, data = _istek(sunucu, "GET", "/agent-profilleri")
    assert code == 200 and data["profiles"][0]["id"] == profile_id
    assert data["profiles"][0]["approval_tools"] == ["send_email"]
    assert _istek(sunucu, "POST", "/agent-profilleri/kaydet", {
        "profile": {**data["profiles"][0], "tool_access": "write"}})[0] == 400
    assert _istek(sunucu, "POST", "/agent-profilleri/sil", {"id": profile_id}) == (200, {"tamam": True})


def test_agent_bound_change_requests_active_run_cancellation(sunucu, monkeypatch):
    profile = agent_profilleri.DEPO.kaydet({"name": "Uzman", "instructions": "Yanıtla."})
    cancelled = []
    monkeypatch.setattr(agent_calistir, "iptal_profil", lambda profile_id: cancelled.append(profile_id) or True)
    code, body = _istek(sunucu, "POST", "/agent-profilleri/kaydet", {
        "profile": {**profile, "max_output_tokens": 512},
    })
    assert code == 200 and body["profile"]["max_output_tokens"] == 512
    assert cancelled == [profile["id"]]


def test_agent_bound_change_waits_for_active_run_before_saving(sunucu, monkeypatch):
    profile = agent_profilleri.DEPO.kaydet({"name": "Uzman", "instructions": "Yanıtla."})
    calls = []

    def cancel(profile_id):
        calls.append(profile_id)
        return len(calls) > 1

    monkeypatch.setattr(agent_calistir, "iptal_profil", cancel)
    request = {"profile": {**profile, "max_output_tokens": 512}}
    code, body = _istek(sunucu, "POST", "/agent-profilleri/kaydet", request)
    assert code == 409 and "bitince" in body["hata"]
    assert agent_profilleri.DEPO.listele()[0]["max_output_tokens"] == profile["max_output_tokens"]
    code, body = _istek(sunucu, "POST", "/agent-profilleri/kaydet", request)
    assert code == 200 and body["profile"]["max_output_tokens"] == 512


def test_tailscale_chat_cannot_select_local_agent_profile(sunucu, monkeypatch):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    profile = agent_profilleri.DEPO.kaydet({"name": "Uzman", "instructions": "Yanıtla."})
    monkeypatch.setattr(agent_calistir, "calistir", lambda *a, **k: pytest.fail("Uzak agent çağrılmamalı"))
    code, body = _istek(sunucu, "POST", "/sor", {
        "mesaj": "özetle", "agent_profile_id": profile["id"],
    }, extra_headers=_uzak_basliklar())
    assert code == 403 and "yerel" in body["hata"]


def test_agent_task_endpoint_is_local_authenticated_and_uses_task_runner(sunucu, monkeypatch):
    assert _istek(sunucu, "POST", "/agent-profilleri/calistir", {
        "profile_id": "expert", "task": "hello"}, ember=False)[0] == 403
    profile = agent_profilleri.DEPO.kaydet({"name": "Uzman", "instructions": "Kısa yanıtla."})
    monkeypatch.setattr(agent_calistir, "calistir", lambda profile_id, task, **kwargs: {
        "status": "completed", "profile_id": profile_id, "result": task})
    code, body = _istek(sunucu, "POST", "/agent-profilleri/calistir", {
        "profile_id": profile["id"], "task": "Günlük planımı özetle."})
    assert code == 200 and body["status"] == "completed"
    assert body["result"] == "Günlük planımı özetle."


def test_agent_delegation_profile_save_run_and_parent_child_audit_through_local_api(sunucu, monkeypatch):
    child = agent_profilleri.DEPO.kaydet({
        "name": "Özetçi", "instructions": "Alt görevi kısa yanıtla.",
        "model_policy": "free_only",
    })
    parent = agent_profilleri.DEPO.kaydet({
        "name": "Koordinatör", "instructions": "Uygun işi alt agente devret.",
        "allow_subagents": True, "subagent_profiles": [child["id"]],
        "max_subagents": 1, "max_depth": 1, "model_policy": "free_only",
    })
    monkeypatch.setattr(agent_calistir, "DEPO", agent_profilleri.DEPO)
    # Simulate a separately verified quota grant; production currently has no such source.
    monkeypatch.setattr(agent_calistir, "_devir_hakem_karari", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(agent_calistir.ember, "sistem_metni", lambda **kwargs: "BASE SECURITY POLICY")

    def fake_akis(task, history, **kwargs):
        if task == "Üst görevi tamamla":
            schema = kwargs["arac_semasi"][0]["function"]
            assert schema["name"].startswith("ember_delegate_")
            args = json.dumps({"tasks": [{"profile_id": child["id"], "task": "Alt özeti hazırla"}]})
            kwargs["arac_yurut"](schema["name"], args)
            yield "Üst sonuç hazır."
        else:
            assert task == "Alt özeti hazırla"
            assert kwargs["arac"] is False and kwargs["arac_semasi"] is None
            assert kwargs["model_policy"] == "free_only"
            yield "Alt sonuç."

    monkeypatch.setattr(agent_calistir.router, "akis", fake_akis)
    code, saved = _istek(sunucu, "POST", "/agent-profilleri/kaydet", {"profile": parent})
    assert code == 200 and saved["profile"]["subagent_profiles"] == [child["id"]]
    code, listed = _istek(sunucu, "GET", "/agent-profilleri")
    assert code == 200
    saved_parent = next(row for row in listed["profiles"] if row["id"] == parent["id"])
    assert saved_parent["allow_subagents"] is True and saved_parent["max_depth"] == 1

    code, result = _istek(sunucu, "POST", "/agent-profilleri/calistir", {
        "profile_id": parent["id"], "task": "Üst görevi tamamla",
    })
    assert code == 200 and result["status"] == "completed"
    assert result["subagents"] == 1 and result["result"] == "Üst sonuç hazır."
    code, activity = _istek(sunucu, "GET", "/agent-etkinlikleri?limit=50")
    assert code == 200
    child_event = next(row for row in activity["events"] if row["profile_id"] == child["id"])
    assert child_event["parent_run_id"] == result["event_id"] and child_event["depth"] == 1
    assert "Alt özeti hazır" not in str(activity)


def test_agent_activity_endpoint_is_local_and_contains_metadata_only(sunucu):
    event_id = agent_etkinlik.baslat("expert", len("özel görev içeriği"))
    agent_etkinlik.baglam(event_id, memory_scope="shared", model_policy="free_only")
    agent_etkinlik.bitir(event_id, status="completed", elapsed_ms=123,
                         provider="test-provider", model="test-model")
    assert _istek(sunucu, "GET", "/agent-etkinlikleri", ember=False)[0] == 403
    code, body = _istek(sunucu, "GET", "/agent-etkinlikleri?limit=50")
    assert code == 200 and len(body["events"]) == 1
    event = body["events"][0]
    assert event["profile_id"] == "expert" and event["memory_scope"] == "shared"
    assert event["model_policy"] == "free_only" and event["elapsed_ms"] == 123
    assert "özel görev içeriği" not in json.dumps(body, ensure_ascii=False)
    assert _istek(sunucu, "GET", "/agent-etkinlikleri?limit=51")[0] == 400


def test_agent_private_memory_api_is_local_profile_scoped_and_user_managed(sunucu, monkeypatch, tmp_path):
    assert _istek(sunucu, "GET", "/agent-hafiza?profile_id=researcher", ember=False)[0] == 403
    assert _istek(sunucu, "POST", "/agent-hafiza/ekle", {
        "profile_id": "researcher", "text": "not"}, ember=False)[0] == 403
    profile = agent_profilleri.DEPO.kaydet({"name": "Araştırmacı", "instructions": "Yanıtla."})
    monkeypatch.setenv("EMBER_HAFIZA_DIZINI", str(tmp_path / "EMBER_Hafiza"))
    code, body = _istek(sunucu, "GET", f"/agent-hafiza?profile_id={profile['id']}")
    assert code == 200 and body["notes"] == []
    code, created = _istek(sunucu, "POST", "/agent-hafiza/ekle", {
        "profile_id": profile["id"], "text": "DGS hedefi ODTÜ."})
    assert code == 200 and created["note"]["text"] == "DGS hedefi ODTÜ."
    code, body = _istek(sunucu, "GET", f"/agent-hafiza?profile_id={profile['id']}")
    assert code == 200 and body["notes"][0]["id"] == created["note"]["id"]
    code, body = _istek(sunucu, "POST", "/agent-hafiza/sil", {
        "profile_id": profile["id"], "id": created["note"]["id"]})
    assert code == 200 and body["tamam"] is True
    assert _istek(sunucu, "GET", f"/agent-hafiza?profile_id={profile['id']}")[1]["notes"] == []
    _istek(sunucu, "POST", "/agent-hafiza/ekle", {
        "profile_id": profile["id"], "text": "Profil silinince bu not da silinir."})
    private_file = agent_hafiza._dosya(profile["id"])
    assert private_file.exists()
    code, body = _istek(sunucu, "POST", "/agent-profilleri/sil", {"id": profile["id"]})
    assert code == 200 and body["tamam"] is True and not private_file.exists()


def test_agent_permission_review_endpoint_reports_closed_tools_and_local_approval_queue(sunucu):
    code, body = _istek(sunucu, "GET", "/agent-yetki-durumu")
    assert code == 200
    assert body["tool_execution_enabled"] is False
    assert body["allowed_tools"] == []
    assert [tool["id"] for tool in body["approval_tools"]] == ["agent_not_ekle"]
    assert body["approval_flow_enabled"] is True and body["pending_approvals"] == 0
    assert body["tool_execution_enabled"] is False


def test_agent_approval_queue_is_local_and_decision_runs_exact_preview(sunucu, monkeypatch):
    eski = dict(araclar_kayit.ARACLAR)
    agent_onay.sifirla_test_icin()
    monkeypatch.setattr(agent_onay.CORE, "record_event", lambda _event: None)
    called = []

    def runner(text, iptal_olayi):
        called.append(text)
        return "tamam"

    araclar_kayit.kaydet(araclar_kayit.Arac(
        ad="approval_test", aciklama="Test işlemi", kaynak="test", risk=araclar_kayit.ONAY,
        parametreler={"type": "object", "properties": {"text": {"type": "string"}},
                      "required": ["text"], "additionalProperties": False},
        islev=lambda **kwargs: "kapalı", onayli_islev=runner,
    ))
    try:
        profile = agent_profilleri.DEPO.kaydet({
            "id": "expert", "name": "Uzman", "instructions": "Öneri oluştur.",
            "approval_tools": ["approval_test"],
        })
        proposal = agent_onay.istek_olustur("approval_test", {"text": "önizlenen değer"}, profile_id=profile["id"])
        assert _istek(sunucu, "GET", "/agent-onaylar", ember=False)[0] == 403
        code, body = _istek(sunucu, "GET", "/agent-onaylar")
        assert code == 200 and body["approvals"][0]["args"] == {"text": "önizlenen değer"}
        code, result = _istek(sunucu, "POST", f"/agent-onaylar/{proposal['id']}/onayla", {})
        assert code == 200 and result["status"] == "completed"
        assert called == ["önizlenen değer"]
        assert _istek(sunucu, "POST", f"/agent-onaylar/{proposal['id']}/onayla", {})[0] == 409
        assert _istek(sunucu, "GET", "/agent-yetki-durumu")[1]["tool_execution_enabled"] is False
        profile2 = agent_profilleri.DEPO.kaydet({
            "id": "expert2", "name": "Uzman 2", "instructions": "Öneri oluştur.",
            "approval_tools": ["approval_test"],
        })
        pending = agent_onay.istek_olustur("approval_test", {"text": "iptal edilmesi gereken"},
                                           profile_id=profile2["id"])
        code, body = _istek(sunucu, "POST", "/agent-profilleri/sil", {"id": profile2["id"]})
        assert code == 200 and body["tamam"] is True
        assert agent_onay.listele() == [] and called == ["önizlenen değer"]
        profile3 = agent_profilleri.DEPO.kaydet({
            "id": "expert3", "name": "Uzman 3", "instructions": "Öneri oluştur.",
            "approval_tools": ["approval_test"],
        })
        agent_onay.istek_olustur("approval_test", {"text": "iptal edilmesi gereken"},
                                 profile_id=profile3["id"])
        code, body = _istek(sunucu, "POST", "/agent-profilleri/kaydet", {
            "profile": {**profile3, "enabled": False}})
        assert code == 200 and body["profile"]["enabled"] is False
        assert agent_onay.listele() == [] and called == ["önizlenen değer"]
    finally:
        agent_onay.sifirla_test_icin()
        araclar_kayit.ARACLAR.clear()
        araclar_kayit.ARACLAR.update(eski)


def test_chat_can_run_selected_agent_profile_through_existing_stream(sunucu, monkeypatch):
    profile = agent_profilleri.DEPO.kaydet({"name": "Özetçi", "instructions": "Kısa yanıtla."})
    monkeypatch.setattr(agent_calistir, "calistir", lambda profile_id, task, **kwargs: {
        "status": "completed", "profile_id": profile_id, "profile_name": "Özetçi",
        "provider": "free-provider", "model": "free-model", "elapsed_ms": 15,
        "result": "Kısa özet."})
    baglanti = http.client.HTTPConnection("127.0.0.1", sunucu, timeout=5)
    baglanti.request("POST", "/sor", body=json.dumps({
        "mesaj": "Bu metni özetle.", "agent_profile_id": profile["id"]}),
        headers={"Content-Type": "application/json", "X-Ember": "1"})
    response = baglanti.getresponse()
    body = response.read().decode("utf-8")
    baglanti.close()
    assert response.status == 200
    assert '"o": "tok", "d": "Kısa özet."' in body
    assert '"o": "bitti"' in body


def test_local_chat_stream_shows_full_data_preview_and_waits_for_one_shot_approval(sunucu, monkeypatch):
    mod = sys.modules["ember_arayuz"]
    events = []
    monkeypatch.setattr(mod.CORE, "record_event", events.append)

    def fake_router(_mesaj, _history, **kwargs):
        approval_id = kwargs["veri_onayla"]({
            "provider": "Test API", "model": "test-model",
            "endpoint": "https://example.test/v1/chat/completions",
            "body": {"model": "test-model", "messages": [{"role": "user", "content": "private preview"}]},
            "data_kind": "sensitive",
        }, kwargs["dur"])
        assert approval_id
        kwargs["veri_onay_sonuc"](approval_id, "completed", 5)
        yield "Yanıt hazır."

    monkeypatch.setattr(router, "akis_denetimli", fake_router)
    baglanti = http.client.HTTPConnection("127.0.0.1", sunucu, timeout=5)
    baglanti.request("POST", "/sor", body=json.dumps({"mesaj": "özel bilgi"}),
                     headers={"Content-Type": "application/json", "X-Ember": "1"})
    response = baglanti.getresponse()
    assert response.status == 200

    def next_event():
        while True:
            line = response.readline()
            if not line:
                return None
            if line.startswith(b"data: "):
                return json.loads(line[6:].decode("utf-8"))

    preview = None
    while True:
        event = next_event()
        assert event is not None
        if event.get("o") == "veri_onayi":
            preview = event
            break
    assert preview["body"]["messages"][0]["content"] == "private preview"
    code, decision = _istek(sunucu, "POST", f"/veri-onaylar/{preview['id']}/onayla", {})
    assert code == 200 and decision["status"] == "approved"
    received = []
    while True:
        event = next_event()
        if event is None:
            break
        received.append(event)
    baglanti.close()

    assert any(event.get("o") == "tok" and event.get("d") == "Yanıt hazır." for event in received)
    assert any(event.get("o") == "bitti" for event in received)
    assert [event.event_type for event in events] == [
        "privacy.transmission.pending", "privacy.transmission.approved", "privacy.transmission.finished",
    ]
    assert all("private preview" not in repr(event.payload) for event in events)


def test_privacy_approval_endpoint_is_local_only(sunucu):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    assert _istek(sunucu, "POST", "/veri-onaylar/" + "a" * 32 + "/onayla", {},
                  extra_headers=_uzak_basliklar())[0] == 403


def test_chat_rejects_non_string_agent_profile_id(sunucu):
    code, body = _istek(sunucu, "POST", "/sor", {
        "mesaj": "test", "agent_profile_id": {"id": "x"}})
    assert code == 400 and body["hata"] == "geçersiz agent profili"


def test_router_panel_contains_agent_profile_and_task_controls(sunucu):
    baglanti = http.client.HTTPConnection("127.0.0.1", sunucu, timeout=5)
    baglanti.request("GET", "/")
    response = baglanti.getresponse()
    html = response.read().decode("utf-8")
    baglanti.close()
    assert response.status == 200
    assert 'data-t="agentlar"' in html
    assert 'id="agent-sec"' in html and "agent_profile_id" in html
    assert 'o.o==="veri_onayi"' in html and 'JSON.stringify(o.body,null,2)' in html
    assert '/veri-onaylar/${encodeURIComponent(o.id||"")}' in html
    assert "Bu isteği gönder" in html and "Maliyet:" in html
    assert "Görevi çalıştır" in html and "/agent-profilleri/calistir" in html
    assert 'name="memory_scope"' in html and "Ortak kişisel hafıza" in html


    assert "memory_scope:get(\"memory_scope\").value" in html
    assert "Bu agente özel · çalıştırmada kapalı (409)" in html and "henüz çalıştırmada desteklenmez" in html
    assert "memory_scope===\"agent\"" in html and "bu notlar şu an görevlere eklenmez" in html
    assert 'name="approval_tools"' in html and 'approval_tools:[...form.querySelectorAll' in html
    assert 'name="allow_subagents"' in html and 'name="subagent_profiles"' in html
    assert 'name="max_subagents"' in html and 'name="allow_paid_subagents"' in html
    assert "en çok iki eşzamanlı çalışır" in html
    assert "Alt çıktı güvenilmeyen veri olarak üst ajana döner" in html
    assert "Doğrudan araç yürütme: kapalı" in html
    assert "Şu anda uygun, iptal destekli onay aracı yok" in html
    assert "Bu agente özel notlar" in html and "/agent-hafiza" in html
    assert "özel hafıza notlarını silmek istiyor musun" in html
    assert "Son agent çalıştırmaları" in html and "/agent-etkinlikleri?limit=50" in html
    assert "Görev ve yanıt metni kaydedilmez" in html
    assert "Agent yetki ve onay durumu" in html
    assert "agent-yetki-durumu" in html and "Onay kuyruğu:" in html
    assert "İşlem önizleme ve onay" in html and "Onayla ve yürüt" in html
    assert "/agent-onaylar" in html


def test_router_panel_displays_observed_quota_and_approval_policy(sunucu):
    panel_path = os.path.join(KLASOR, "web", "panel.html")
    with open(panel_path, encoding="utf-8") as file:
        panel = file.read()
    assert "kotaGozlemi" in panel and "kalan kota: bilinmiyor" in panel
    assert "Onay ekranı henüz tamamlanmadı" not in panel


def test_combo_ekle_listele_rota_ata_sil(sunucu):
    a, b = _api("a"), _api("b")
    kod, v = _istek(sunucu, "POST", "/combolar/ekle", {
        "ad": "ana", "strateji": "round_robin",
        "dugumler": [{"tip": "api", "id": a["id"]}, {"tip": "api", "id": b["id"], "agirlik": 5}]})
    assert kod == 200 and v["tamam"]
    cid = v["id"]
    assert _istek(sunucu, "POST", "/combolar/rota", {"sinif": "kod", "combo": cid})[0] == 200
    kod, g = _istek(sunucu, "GET", "/combolar")
    assert kod == 200 and g["rotalar"]["kod"] == cid
    assert g["combolar"][0]["kullanan"] == ["kod"] and g["combolar"][0]["dugumler"][1]["ad"] == "b"
    assert _istek(sunucu, "POST", "/combolar/sil", {"id": cid})[0] == 200
    assert _istek(sunucu, "GET", "/combolar")[1]["combolar"] == []


def test_otomatik_ucretsiz_rota_arayuzden_secilebilir(sunucu):
    _api("ucretsiz", maliyet="free")
    kod, cevap = _istek(sunucu, "POST", "/combolar/rota", {
        "sinif": "sohbet", "combo": combo.OTOMATIK_UCRETSIZ_ONCE})
    assert kod == 200 and cevap["tamam"]
    _, gorunum = _istek(sunucu, "GET", "/combolar")
    assert gorunum["rotalar"]["sohbet"] == combo.OTOMATIK_UCRETSIZ_ONCE
    kod, cevap = _istek(sunucu, "POST", "/combolar/rota", {
        "sinif": "sohbet", "combo": combo.OTOMATIK_UCRETSIZ_YALNIZCA})
    assert kod == 200 and cevap["tamam"]
    _, gorunum = _istek(sunucu, "GET", "/combolar")
    assert gorunum["rotalar"]["sohbet"] == combo.OTOMATIK_UCRETSIZ_YALNIZCA


def test_hatali_istekler_400_ve_okunur_mesaj(sunucu):
    kod, v = _istek(sunucu, "POST", "/combolar/ekle", {"ad": ""})
    assert kod == 400 and "boş" in v["hata"]


def test_ses_transcriptleri_yerel_listelenir_ve_silinebilir(sunucu):
    ses_kayit.kaydet("Ham transcript", "Temiz transcript", "telefon", "vosk-local", 12,
                     "ollama-cleaner", 8)
    assert _istek(sunucu, "GET", "/ses-kayitlari", ember=False)[0] == 403
    kod, response = _istek(sunucu, "GET", "/ses-kayitlari")
    assert kod == 200 and response["kayitlar"][0]["raw_text"] == "Ham transcript"
    assert response["kayitlar"][0]["clean_text"] == "Temiz transcript"
    kod, response = _istek(sunucu, "POST", "/ses-kayitlari/sil", {})
    assert kod == 200 and response["silinen"] == 1
    assert _istek(sunucu, "GET", "/ses-kayitlari")[1]["kayitlar"] == []


def test_ses_saglayici_test_endpoint(sunucu, monkeypatch):
    mod = sys.modules["ember_arayuz"]
    monkeypatch.setattr(mod.ses_router, "saglayici_testi", lambda provider_id, ema_ready=False: {
        "ok": True, "mesaj": "Sağlayıcı erişilebilir.", "ms": 3,
    })
    kod, response = _istek(sunucu, "POST", "/ses-apiler/test", {"id": "eleven-main"})
    assert kod == 200 and response["ok"] is True and response["ms"] == 3
    kod, v = _istek(sunucu, "POST", "/combolar/ekle", {"ad": "x", "dugumler": [{"tip": "api", "id": "yok"}]})
    assert kod == 400
    assert _istek(sunucu, "POST", "/combolar/rota", {"sinif": "sticky"})[0] == 400
    assert _istek(sunucu, "POST", "/combolar/bilinmeyen", {})[0] == 404


def test_dongu_arayuzden_de_reddedilir(sunucu):
    a = _api("a")
    x = _istek(sunucu, "POST", "/combolar/ekle", {"ad": "X", "dugumler": [{"tip": "api", "id": a["id"]}]})[1]["id"]
    y = _istek(sunucu, "POST", "/combolar/ekle", {"ad": "Y", "dugumler": [{"tip": "combo", "id": x}]})[1]["id"]
    kod, v = _istek(sunucu, "POST", "/combolar/guncelle", {"id": x, "ad": "X", "dugumler": [{"tip": "combo", "id": y}]})
    assert kod == 400 and "Döngü" in v["hata"]


def test_api_silinince_combo_dugumu_de_gider(sunucu):
    a, b = _api("a"), _api("b")
    cid = _istek(sunucu, "POST", "/combolar/ekle", {"ad": "k", "dugumler": [{"tip": "api", "id": a["id"]},
                                                                           {"tip": "api", "id": b["id"]}]})[1]["id"]
    assert _istek(sunucu, "POST", "/apiler/sil", {"id": a["id"]})[0] == 200
    dugumler = _istek(sunucu, "GET", "/combolar")[1]["combolar"][0]["dugumler"]
    assert [d["id"] for d in dugumler] == [b["id"]] and cid


def test_gunluk_en_yeni_basta_ve_mesaj_metni_icermez(sunucu):
    router.GUNLUK.append({"t": 1.0, "sinif": "sohbet", "combo": "API sırası", "yol": [{"ad": "A", "sonuc": "tamam", "kod": 200, "ms": 5}],
                          "tamam": True, "saglayici": "A", "model": "m", "ilk_ms": 7, "ms": 9})
    router.GUNLUK.append({"t": 2.0, "sinif": "kod", "combo": "ana", "yol": [], "tamam": False, "saglayici": "", "model": "",
                          "ilk_ms": None, "ms": 3})
    kod, v = _istek(sunucu, "GET", "/gunluk")
    assert kod == 200 and [k["sinif"] for k in v["kayitlar"]] == ["kod", "sohbet"]
    assert "mesaj" not in json.dumps(v)


def test_bildirim_api_liste_okundu_kapat_ve_ayarlar(sunucu):
    # Bildirim merkezi gerçek EventBus'e bağlı olmalı; ham kullanıcı içeriği üretmez.
    from cekirdek import CORE
    CORE.event_bus.publish("system.alert.raised", source="telemetry_thresholds", severity="warning",
                           payload={"alert_key": "disk_low", "metric": "disk.free", "value": 4.0,
                                    "threshold": 5.0, "unit": "percent", "level": "warning"})
    kod, data = _istek(sunucu, "GET", "/api/notifications")
    assert kod == 200 and data["unread_count"] == 1
    item = data["items"][0]
    assert item["title"] == "Disk alanı azaldı"
    assert _istek(sunucu, "POST", "/api/notifications/read", {"id": item["id"]})[1]["updated"] == 1
    assert _istek(sunucu, "GET", "/api/notifications")[1]["unread_count"] == 0
    assert _istek(sunucu, "POST", "/api/notifications/dismiss", {"id": item["id"]})[1]["tamam"] is True
    kod, result = _istek(sunucu, "POST", "/api/notifications/settings", {
        "settings": {"quiet_hours_enabled": True, "quiet_start": "22:00", "quiet_end": "07:00"}
    })
    assert kod == 200 and result["settings"]["quiet_hours_enabled"] is True


def test_bildirim_api_yetkisiz_istekleri_reddeder(sunucu):
    assert _istek(sunucu, "GET", "/api/notifications", ember=False)[0] == 403
    assert _istek(sunucu, "POST", "/api/notifications/settings", {"settings": {"enabled": False}}, ember=False)[0] == 403


def test_bildirim_api_gecersiz_ayar_400_doner(sunucu):
    kod, data = _istek(sunucu, "POST", "/api/notifications/settings", {
        "settings": {"quiet_hours_enabled": True, "quiet_start": "bozuk"}
    })
    assert kod == 400 and "HH:MM" in data["hata"]


def _uzak_basliklar(login="owner@example.com", origin="https://ember-host.tailnet-name.ts.net"):
    return {
        "Tailscale-User-Login": login,
        "Tailscale-User-Name": "Owner",
        "Origin": origin,
        "Sec-Fetch-Site": "same-origin",
    }


def test_tailscale_uzak_erisim_sadece_izinli_kimlik_ve_origin(sunucu):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    baglanti = http.client.HTTPConnection("127.0.0.1", sunucu, timeout=5)
    baglanti.request("GET", "/", headers=_uzak_basliklar())
    response = baglanti.getresponse()
    body = response.read()
    baglanti.close()
    assert response.status == 200 and b"EMBER" in body


def test_tailscale_uzak_yonetim_ekranlari_kapali(sunucu):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    for path in ("/panel", "/apiler", "/combolar", "/gunluk", "/araclar", "/agent-profilleri", "/agent-etkinlikleri", "/agent-yetki-durumu", "/agent-onaylar"):
        assert _istek(sunucu, "GET", path, extra_headers=_uzak_basliklar())[0] == 403


def test_tailscale_yetkisiz_kullanici_ve_yanlis_origin_reddedilir(sunucu):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    assert _istek(sunucu, "GET", "/", extra_headers=_uzak_basliklar("other@example.com"))[0] == 403
    assert _istek(sunucu, "POST", "/sor", {"mesaj": "test"}, extra_headers=_uzak_basliklar(origin="https://other.tailnet-name.ts.net"))[0] == 403


def test_tailscale_pwa_dosyalari_servis_edilir(sunucu):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    for path in ("/manifest.webmanifest", "/service-worker.js", "/ember-icon-192.png", "/ember-icon-512.png", "/ember-icon-180.png"):
        baglanti = http.client.HTTPConnection("127.0.0.1", sunucu, timeout=5)
        baglanti.request("GET", path, headers=_uzak_basliklar())
        response = baglanti.getresponse()
        body = response.read()
        baglanti.close()
        assert response.status == 200 and body


def test_tailscale_uzak_masaustu_islemleri_reddedilir(sunucu):
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    for path in ("/ses", "/ses/yenile", "/uyan", "/mikrofon", "/araclar/yenile", "/apiler/ekle", "/apiler/veri_ayari", "/agent-profilleri/kaydet", "/agent-profilleri/sil", "/agent-profilleri/calistir"):
        assert _istek(sunucu, "POST", path, {}, extra_headers=_uzak_basliklar())[0] == 403


def test_tailscale_telefon_nabzi_masaustu_penceresini_acik_saymaz(sunucu):
    from ember_arayuz import D
    remote_access.save_config("owner@example.com")
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")
    D["nabiz_goruldu"] = False
    D["son_nabiz"] = 0.0
    kod, data = _istek(sunucu, "GET", "/nabiz", extra_headers=_uzak_basliklar())
    assert kod == 200 and data["uzak_erisim"] is True
    assert data["arka_plan"] is False
    assert D["nabiz_goruldu"] is False


def test_eski_ngrok_ileri_basliklari_uzak_erisim_acamaz(sunucu):
    sahte_ngrok = {
        "X-Forwarded-Host": "moonrise-oink-reproduce.ngrok-free.dev",
        "X-Forwarded-Proto": "https",
        "Origin": "https://moonrise-oink-reproduce.ngrok-free.dev",
    }
    assert _istek(sunucu, "GET", "/", extra_headers=sahte_ngrok)[0] == 403
    assert _istek(sunucu, "POST", "/sor", {"mesaj": "test"}, extra_headers=sahte_ngrok)[0] == 403


def test_local_manager_nabzi_masaustu_penceresini_acik_saymaz(sunucu):
    from ember_arayuz import D
    D["nabiz_goruldu"] = False
    D["son_nabiz"] = 0.0
    kod, data = _istek(sunucu, "GET", "/nabiz?yonetici=1")
    assert kod == 200 and data["uzak_erisim"] is False
    assert D["nabiz_goruldu"] is False


# ---------------------------------------------------------------------------
# Model listesi ve "çalışanı bul" (9Router gibi yerel yönlendiriciler)
# ---------------------------------------------------------------------------
@pytest.fixture
def sahte_yonlendirici():
    from http.server import BaseHTTPRequestHandler

    class Y(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _gonder(self, kod, nesne):
            veri = json.dumps(nesne).encode()
            self.send_response(kod)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(veri)))
            self.end_headers()
            self.wfile.write(veri)

        def do_GET(self):
            if self.path == "/v1/models":
                self._gonder(200, {"data": [{"id": "iyi", "owned_by": "combo"},
                                            {"id": "kotu", "owned_by": "combo"},
                                            {"id": "tek-model", "owned_by": "x"}]})
            else:
                self._gonder(404, {})

        def do_POST(self):
            govde = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if govde.get("model") == "iyi":
                self._gonder(200, {"choices": [{"message": {"content": "merhaba"}}]})
            else:
                self._gonder(400, {"type": "error", "error": {"type": "api_error",
                                   "message": "Upstream request failed: Model is unavailable."}})

    s = ThreadingHTTPServer(("127.0.0.1", 0), Y)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield "http://localhost:%d/v1/chat/completions" % s.server_address[1]
    s.shutdown()


def test_modeller_adresi():
    assert apiler.modeller_adresi("http://localhost:20128/v1/chat/completions") == "http://localhost:20128/v1/models"
    assert apiler.modeller_adresi("https://api.groq.com/openai/v1/chat/completions") == "https://api.groq.com/openai/v1/models"


def test_model_listesi_ve_calisani_bul(sunucu, sahte_yonlendirici):
    kod, v = _istek(sunucu, "POST", "/apiler/modeller", {"adres": sahte_yonlendirici})
    assert kod == 200 and [m["id"] for m in v["modeller"]] == ["iyi", "kotu", "tek-model"]
    kod, v = _istek(sunucu, "POST", "/apiler/modeller_dene",
                    {"adres": sahte_yonlendirici, "idler": ["iyi", "kotu"]})
    assert kod == 200
    sonuc = {x["id"]: x for x in v["sonuclar"]}
    assert sonuc["iyi"]["tamam"] is True
    assert sonuc["kotu"]["tamam"] is False and "çalıştıramıyor" in sonuc["kotu"]["mesaj"]


def test_model_listesi_adres_hatasi(sunucu):
    kod, v = _istek(sunucu, "POST", "/apiler/modeller", {"adres": "localhost"})
    assert kod == 400 and "http" in v["hata"]
