# -*- coding: utf-8 -*-
"""Sunucu güvenliği ve yerel mikrofon/uyandırma uçları: uzak istemci mikrofona ve uyandırma sinyaline erişemez."""
import http.client
import json
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

import test_arayuz_api as ta
from ember_depo import EmberDepo

HOST = "moonrise-oink-reproduce.ngrok-free.dev"
ORIGIN = f"https://{HOST}"


@pytest.fixture
def sv(tmp_path, monkeypatch):
    monkeypatch.setattr(ta.apiler, "DOSYA", tmp_path / "data" / "apiler.json")
    monkeypatch.setattr(ta.combo, "DOSYA", tmp_path / "data" / "combolar.json")
    monkeypatch.setattr(ta.remote_access, "CONFIG_PATH", tmp_path / "data" / "remote_access.json")
    mod = ta._arayuz_yukle()
    monkeypatch.setattr(mod, "VERI", tmp_path)
    monkeypatch.setattr(mod, "depo", EmberDepo(tmp_path / "ember.sqlite"))
    s = ThreadingHTTPServer(("127.0.0.1", 0), mod.H)
    s.daemon_threads = True
    monkeypatch.setattr(mod, "PORT", s.server_address[1])
    threading.Thread(target=s.serve_forever, daemon=True).start()
    mod.D.update(nabiz_goruldu=False, son_nabiz=0.0, kapanis=None, canli=0.0, aktif=False)
    mod.es = None
    mod.dur.clear()
    yield mod, s.server_address[1]
    s.shutdown()
    s.server_close()


def req(port, method, path, payload=None, headers=None, raw_body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    h = {"Host": f"127.0.0.1:{port}"}
    if payload is not None:
        h["Content-Type"] = "application/json"
        h["X-Ember"] = "1"
    h.update(headers or {})
    body = raw_body if raw_body is not None else (json.dumps(payload).encode() if payload is not None else None)
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    data = r.read()
    result = (r.status, dict(r.getheaders()), data)
    c.close()
    try:
        return (*result[:2], json.loads(data or b"{}"))
    except (ValueError, TypeError):
        return (*result[:2], data)


def local_post(port, path, payload=None, **headers):
    extra = {"Content-Type": "application/json", "X-Ember": "1", **headers}
    return req(port, "POST", path, payload=payload or {}, headers=extra)


def legacy_ngrok_headers(*, origin=True, forwarded_host=None, forwarded_proto="https"):
    h = {
        "X-Forwarded-Host": forwarded_host or HOST,
        "X-Forwarded-Proto": forwarded_proto,
    }
    if origin:
        h["Origin"] = ORIGIN
    return h


def tailscale_headers(*, origin=True, login="owner@example.com"):
    h = {
        "Tailscale-User-Login": login,
        "Tailscale-User-Name": "Owner",
        "Sec-Fetch-Site": "same-origin" if origin else "none",
    }
    if origin:
        h["Origin"] = "https://ember-host.tailnet-name.ts.net"
    return h


def allow_remote_owner():
    ta.remote_access.save_config("owner@example.com")
    ta.remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net")


def test_local_nabiz_reports_wake_state_and_signal(sv):
    mod, port = sv
    status, _, health = req(port, "GET", "/nabiz")
    assert status == 200
    assert health["uyan"] == {"n": 0, "komut": "", "t": 0.0}
    assert health["uyanici"]["mod"] in {"kapali", "dinliyor", "komut", "basliyor", "hata"}
    assert health["mikrofon"] == health["uyanici"]["mod"]


def test_remote_nabiz_never_exposes_microphone_or_wake_state(sv):
    mod, port = sv
    allow_remote_owner()
    mod.D["uyan"] = {"n": 3, "komut": "gizli komut", "t": time.time()}
    status, _, health = req(port, "GET", "/nabiz", headers=tailscale_headers())
    assert status == 200 and health["uzak_erisim"] is True
    assert health["mikrofon"] == "devre_disi"
    assert health["uyan"] is None and health["uyanici"] is None
    assert "gizli komut" not in json.dumps(health)


def test_remote_cannot_use_wake_or_microphone_endpoints(sv):
    mod, port = sv
    allow_remote_owner()
    headers = tailscale_headers()
    headers.update({"Content-Type": "application/json", "X-Ember": "1"})
    for yol, govde in (("/uyan", {"tur": "ad", "komut": "merhaba"}), ("/mikrofon", {"acik": True})):
        status, _, _ = req(port, "POST", yol, payload=govde, headers=headers)
        assert status == 403, yol
    assert mod.D["uyan"]["n"] == 0


def test_uyan_ad_signal_reaches_page_and_counts(sv):
    mod, port = sv
    status, _, r = local_post(port, "/uyan", {"tur": "ad", "komut": "saat kaç"})
    assert status == 200 and "yoksayildi" not in r
    assert mod.D["uyan"]["n"] == 1 and mod.D["uyan"]["komut"] == "saat kaç"
    status, _, health = req(port, "GET", "/nabiz")
    assert health["uyan"]["n"] == 1 and health["uyan"]["komut"] == "saat kaç"


def test_uyan_ad_is_ignored_while_ember_is_speaking(sv):
    mod, port = sv
    mod.es = SahteSes()
    mod.seviye["t"] = time.time()
    status, _, r = local_post(port, "/uyan", {"tur": "ad", "komut": "ben kendim"})
    assert status == 200 and r["yoksayildi"] is True
    assert mod.D["uyan"]["n"] == 0


def test_uyan_dur_stops_speaking_ember_but_not_idle(sv):
    mod, port = sv
    local_post(port, "/uyan", {"tur": "dur"})
    assert not mod.dur.is_set()                      # susan bir şey yokken sinyal boşa gider
    mod.es = SahteSes()
    mod.seviye["t"] = time.time()
    local_post(port, "/uyan", {"tur": "dur"})
    assert mod.dur.is_set()


def test_uyan_unknown_type_and_long_command_are_bounded(sv):
    mod, port = sv
    assert local_post(port, "/uyan", {"tur": "sistem_komutu"})[0] == 400
    local_post(port, "/uyan", {"tur": "ad", "komut": "x" * 5000})
    assert len(mod.D["uyan"]["komut"]) == 500


def test_mikrofon_endpoint_writes_control_and_starts_listener(sv, monkeypatch):
    mod, port = sv
    basladi = []
    monkeypatch.setattr(mod, "uyandirici_baslat", lambda: basladi.append(1) or True)
    status, _, r = local_post(port, "/mikrofon", {"acik": True})
    assert status == 200 and r["tamam"] is True and r["acik"] is True
    assert json.loads((mod.VERI / "mikrofon_kontrol.json").read_text(encoding="utf-8"))["acik"] is True
    assert basladi == [1]
    status, _, r = local_post(port, "/mikrofon", {"acik": False})
    assert status == 200 and r["acik"] is False
    assert json.loads((mod.VERI / "mikrofon_kontrol.json").read_text(encoding="utf-8"))["acik"] is False
    assert basladi == [1]                            # kapatırken dinleyici yeniden başlatılmaz
    assert local_post(port, "/mikrofon", {"acik": "evet"})[0] == 400


def test_first_run_microphone_is_off_until_local_preference(sv, tmp_path, monkeypatch):
    mod, _ = sv
    basladi = []
    monkeypatch.setattr(mod, "uyandirici_baslat", lambda: basladi.append(True) or True)

    assert mod.uyandirici_tercihini_uygula() is False
    ayar = json.loads((tmp_path / "mikrofon_kontrol.json").read_text(encoding="utf-8"))
    assert ayar["acik"] is False
    assert basladi == []

    mod.mikrofon_kontrol_yaz(True)
    assert mod.uyandirici_tercihini_uygula() is True
    assert basladi == [True]


def test_local_tts_is_loaded_only_after_audio_is_enabled(sv, monkeypatch):
    mod, port = sv
    assert mod.D["ses"] == "devre_disi" and mod.D["ses_acik"] is False
    monkeypatch.setattr(mod.ses_apis, "tum", lambda: {"enabled": False})
    monkeypatch.setattr(mod.ses_router, "tts_provider", lambda: [{"kind": "ema"}])
    baslatmalar = []
    monkeypatch.setattr(mod, "ses_yenilemeyi_baslat", lambda: baslatmalar.append(True))

    status, _, data = local_post(port, "/ses")

    assert status == 200
    assert data == {"ses_acik": True, "ses": "yukleniyor"}
    assert baslatmalar == [True]


def test_cloud_tts_enable_does_not_load_local_ema(sv, monkeypatch):
    mod, port = sv
    mod.D.update(ses="devre_disi", ses_acik=False)
    monkeypatch.setattr(mod.ses_apis, "tum", lambda: {"enabled": True})
    monkeypatch.setattr(mod.ses_router, "tts_provider", lambda: [{"kind": "elevenlabs"}])
    baslatmalar = []
    monkeypatch.setattr(mod, "ses_yenilemeyi_baslat", lambda: baslatmalar.append(True))

    status, _, enabled = local_post(port, "/ses")
    assert status == 200 and enabled == {"ses_acik": True, "ses": "devre_disi"}
    assert baslatmalar == []

    status, _, disabled = local_post(port, "/ses")
    assert status == 200 and disabled["ses_acik"] is False


def test_bekci_kapanirken_http_sunucusunu_telemetriyi_ve_sureci_siralar(sv, monkeypatch):
    mod, _ = sv
    cagrilar = []

    class FakeServer:
        def shutdown(self):
            cagrilar.append("shutdown")

        def server_close(self):
            cagrilar.append("server_close")

    monkeypatch.setattr(mod.CORE, "stop_telemetry", lambda: cagrilar.append("telemetry_stop"))
    monkeypatch.setattr(mod.os, "_exit", lambda code: cagrilar.append(("exit", code)))
    mod.D["kapanis"] = -1.0

    mod.bekci(FakeServer())

    assert cagrilar == ["shutdown", "server_close", "telemetry_stop", ("exit", 0)]


def test_bekci_sunucu_durdurma_hatasi_sonraki_kapanislari_engellemez(sv, monkeypatch):
    mod, _ = sv
    cagrilar = []

    class FakeServer:
        def shutdown(self):
            cagrilar.append("shutdown")
            raise OSError("test")

        def server_close(self):
            cagrilar.append("server_close")

    monkeypatch.setattr(mod.CORE, "stop_telemetry", lambda: cagrilar.append("telemetry_stop"))
    monkeypatch.setattr(mod.os, "_exit", lambda code: cagrilar.append(("exit", code)))
    mod.D["kapanis"] = -1.0

    mod.bekci(FakeServer())

    assert cagrilar == ["shutdown", "server_close", "telemetry_stop", ("exit", 0)]


def test_uyandirici_baslat_does_nothing_outside_windows(sv, monkeypatch):
    mod, _ = sv
    monkeypatch.setattr(mod.os, "name", "posix")
    assert mod.uyandirici_baslat() is False


def test_shortcut_open_still_opens_existing_app(sv):
    mod, port = sv
    status, _, result = local_post(port, "/uyan", {"tur": "ac"})
    assert status == 200
    assert result["sayfa"] is False and result["konusuyor"] is False


def test_gecmis_requires_client_marker(sv):
    mod, port = sv
    status, _, _ = req(port, "GET", "/gecmis")
    assert status == 403
    status, _, _ = req(port, "GET", "/gecmis", headers={"X-Ember": "1"})
    assert status == 200


def test_security_headers_are_present(sv):
    _, port = sv
    status, headers, _ = req(port, "GET", "/nabiz")
    assert status == 200
    assert headers["Permissions-Policy"] == "microphone=(), camera=(), geolocation=()"
    allow_remote_owner()
    _, uzak, _ = req(port, "GET", "/nabiz", headers=tailscale_headers())
    assert uzak["Permissions-Policy"] == "microphone=(self), camera=(), geolocation=()"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]


def test_legacy_ngrok_ileri_basliklari_get_icin_kabul_edilmez(sv):
    _, port = sv
    headers = legacy_ngrok_headers(origin=False,
        forwarded_host="attacker.example, " + HOST, forwarded_proto="http, https")
    status, headers_out, _ = req(port, "GET", "/", headers=headers)
    assert status == 403
    assert headers_out.get("Strict-Transport-Security") is None

    headers = legacy_ngrok_headers(origin=False,
        forwarded_host=HOST + ", attacker.example")
    assert req(port, "GET", "/", headers=headers)[0] == 403


def test_legacy_ngrok_ileri_basliklari_post_icin_kabul_edilmez(sv):
    _, port = sv
    good_looking_but_spoofable = legacy_ngrok_headers()
    good_looking_but_spoofable.update({"Content-Type": "application/json", "X-Ember": "1"})
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        headers = {"Host": f"127.0.0.1:{port}", **good_looking_but_spoofable}
        connection.request("POST", "/kapat", body=b"{}", headers=headers)
        response = connection.getresponse()
        assert response.status == 403
        response.read()

        # Reddedilen küçük POST gövdesi içeriksiz tüketildiği için keep-alive güvenle sürer.
        connection.request("GET", "/nabiz", headers={"Host": f"127.0.0.1:{port}"})
        response = connection.getresponse()
        assert response.status == 200
        response.read()
    finally:
        connection.close()

    bad_origin = legacy_ngrok_headers()
    bad_origin["Origin"] = "https://attacker.example"
    bad_origin.update({"Content-Type": "application/json", "X-Ember": "1"})
    assert req(port, "POST", "/kapat", payload={}, headers=bad_origin)[0] == 403


def test_public_host_tailscale_kimligi_olmadan_kabul_edilmez(sv):
    _, port = sv
    allow_remote_owner()
    headers = tailscale_headers()
    headers["Host"] = HOST
    assert req(port, "GET", "/nabiz", headers=headers)[0] == 403


def test_tailscale_remote_close_does_not_stop_local_server(sv):
    mod, port = sv
    allow_remote_owner()
    mod.D["kapanis"] = None
    headers = tailscale_headers()
    headers.update({"Content-Type": "application/json", "X-Ember": "1"})
    status, _, result = req(port, "POST", "/kapat", payload={}, headers=headers)
    assert status == 200 and result["tamam"] is True
    assert mod.D["kapanis"] is None


def test_remote_forwarded_headers_never_override_tailscale_allowlist(sv):
    _, port = sv
    allow_remote_owner()
    headers = legacy_ngrok_headers(origin=False,
        forwarded_host="evil.example, " + HOST, forwarded_proto="http, https")
    assert req(port, "GET", "/nabiz", headers=headers)[0] == 403

def test_post_body_has_one_megabyte_limit(sv):
    _, port = sv
    headers = {"Host": f"127.0.0.1:{port}", "X-Ember": "1",
               "Content-Type": "application/json", "Content-Length": "1048577"}
    status, _, result = req(port, "POST", "/sifirla", headers=headers, raw_body=b"")
    assert status == 413
    assert "1 MB" in result["hata"]


def test_task_and_reminder_endpoints_roundtrip(sv):
    _, port = sv
    status, _, result = local_post(port, "/api/gorevler", {
        "baslik": "Ember uzak erişimini doğrula", "oncelik": 2,
        "proje": "EMBER", "etiketler": ["guvenlik", "test"]
    })
    assert status == 200 and result["tamam"] is True
    task_id = result["gorev"]["id"]

    status, _, listing = req(port, "GET", "/api/gorevler?durum=acik", headers={"X-Ember": "1"})
    assert status == 200 and listing["gorevler"][0]["id"] == task_id

    status, _, changed = local_post(port, "/api/gorevler/durum", {"id": task_id, "durum": "suruyor"})
    assert status == 200 and changed["gorev"]["durum"] == "suruyor"

    status, _, reminder = local_post(port, "/api/hatirlaticilar", {
        "baslik": "Ember mobil erişim ayarını gözden geçir",
        "hatirlatma": "2026-12-01T09:00:00+03:00", "gorev_id": task_id
    })
    assert status == 200 and reminder["tamam"] is True

    status, _, reminders = req(port, "GET", "/api/hatirlaticilar", headers={"X-Ember": "1"})
    assert status == 200 and reminders["hatirlaticilar"][0]["gorev_id"] == task_id


def test_task_api_accepts_bounded_subtask_and_rejects_invalid_parent(sv):
    _, port = sv
    status, _, parent = local_post(port, "/api/gorevler", {"baslik": "Agent kabul testi"})
    assert status == 200
    parent_id = parent["gorev"]["id"]
    status, _, child = local_post(port, "/api/gorevler", {
        "baslik": "Üst-alt auditini doğrula", "parent_id": parent_id,
    })
    assert status == 200 and child["gorev"]["parent_id"] == parent_id
    status, _, rejected = local_post(port, "/api/gorevler", {
        "baslik": "Geçersiz parent", "parent_id": True,
    })
    assert status == 400 and "tam sayı" in rejected["hata"]


def test_task_page_exposes_parent_task_selection_and_completion_rule(sv):
    _, port = sv
    status, headers, html = req(port, "GET", "/gorevler", headers={"X-Ember": "1"})
    assert status == 200 and "text/html" in headers.get("Content-Type", "")
    html = html.decode("utf-8")
    assert 'id="task-parent"' in html and "parent_id:parent?+parent:null" in html
    assert "üst görev, açık alt işleri bitmeden tamamlanamaz" in html
    assert "Üst görev:" in html
    assert "data-history-toggle" in html and "/api/gorevler/gecmis?id=" in html


def test_task_history_is_local_metadata_only(sv):
    _, port = sv
    status, _, created = local_post(port, "/api/gorevler", {
        "baslik": "PRIVATE TASK TITLE DO NOT RETURN",
    })
    assert status == 200
    task_id = created["gorev"]["id"]
    local_post(port, "/api/gorevler/durum", {"id": task_id, "durum": "suruyor"})
    assert req(port, "GET", f"/api/gorevler/gecmis?id={task_id}")[0] == 403
    status, _, history = req(port, "GET", f"/api/gorevler/gecmis?id={task_id}", headers={"X-Ember": "1"})
    assert status == 200 and len(history["gecmis"]) == 2
    assert history["gecmis"][0]["olay"] == "gorev_durumu_degisti"
    assert history["gecmis"][0]["ayrinti"]["durum"] == "suruyor"
    assert "PRIVATE TASK TITLE" not in str(history)
    assert "ayrinti_json" not in history["gecmis"][0]
    assert req(port, "GET", "/api/gorevler/gecmis?id=bozuk", headers={"X-Ember": "1"})[0] == 400
    assert req(port, "GET", "/api/gorevler/gecmis?id=99999", headers={"X-Ember": "1"})[0] == 404


# Uyandırıcı uçtan uca testleri (test_uyandirici_entegrasyon.py) bu yardımcıları kullanır.
class SahteSes:
    def __init__(self):
        import queue
        self.ses_q = queue.Queue()
        import threading as _threading
        self.iptal = _threading.Event()


def cagir(port, yol, govde=None, yontem=None, baslik=None):
    """Eski entegrasyon testleri için uyumluluk sarmalayıcısı."""
    method = yontem or ("POST" if govde is not None else "GET")
    headers = {"Host": f"127.0.0.1:{port}", "X-Ember": "1", "Content-Type": "application/json"}
    headers.update(baslik or {})
    status, _, body = req(port, method, yol, payload=govde if method == "POST" else None,
                          headers=headers)
    return status, body


def test_not_komutu_sohbette_modele_gitmeden_calisir(sv, tmp_path, monkeypatch):
    import kisisel_hafiza as kh
    mod, port = sv
    monkeypatch.setenv("EMBER_HAFIZA_DIZINI", str(tmp_path / "EMBER_Hafiza"))
    monkeypatch.setattr(mod, "llm_akis", lambda *a, **k: (_ for _ in ()).throw(AssertionError("LLM çağrılmamalıydı")))
    status, _, govde = local_post(port, "/sor", {"mesaj": "not al: sabah koşusu"})
    assert status == 200 and b"Not al" in govde
    notlar = kh.son_notlar()
    assert [n["metin"] for n in notlar] == ["sabah koşusu"] and notlar[0]["kaynak"] == "pc"


# ---- Telefon bas-konuş (/ses-metin) ----
def _pcm(sn=1.0):
    return b"\x01\x00" * int(16000 * sn)


def ses_post(port, body, headers=None, ctype="application/octet-stream"):
    h = {"Content-Type": ctype, "X-Ember": "1", **(headers or {})}
    return req(port, "POST", "/ses-metin", headers=h, raw_body=body)


class SahteVosk:
    class Model:
        def __init__(self, yol): pass

    class KaldiRecognizer:
        def __init__(self, model, hz): self.n = 0
        def AcceptWaveform(self, b): self.n += len(b)
        def FinalResult(self): return json.dumps({"text": "  müzik   aç "})

    @staticmethod
    def SetLogLevel(x): pass


def test_ses_metin_remote_owner_gets_text(sv, monkeypatch):
    import sys
    import telefon_ses
    allow_remote_owner()
    monkeypatch.setitem(sys.modules, "vosk", SahteVosk)
    monkeypatch.setattr(telefon_ses, "hazir_mi", lambda: {"hazir": True, "neden": ""})
    monkeypatch.setitem(telefon_ses._model, "nesne", None)
    status, _, data = ses_post(sv[1], _pcm(), tailscale_headers())
    assert status == 200 and data["metin"] == "müzik aç"
    assert data["ses_modu"] == "voice_chat"
    assert data["stt_ms"] >= 0 and data["temizleme_ms"] >= 0


def test_ses_metin_validations(sv, monkeypatch):
    import telefon_ses
    port = sv[1]
    assert ses_post(port, b"")[0] == 400
    assert ses_post(port, b"\x00" * 100)[0] == 400
    assert ses_post(port, _pcm(31))[0] == 413
    assert ses_post(port, _pcm(), ctype="application/json")[0] == 415
    monkeypatch.setattr(telefon_ses, "hazir_mi", lambda: {"hazir": False, "neden": "yok"})
    monkeypatch.setitem(telefon_ses._model, "nesne", None)
    assert ses_post(port, _pcm())[0] == 503
    c = req(port, "POST", "/ses-metin", headers={"Content-Type": "application/octet-stream"}, raw_body=_pcm())
    assert c[0] == 403


def test_ses_metin_gecersiz_tur_govdeyi_tuketip_keep_alivei_korur(sv):
    port = sv[1]
    baglanti = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        baglanti.request(
            "POST", "/ses-metin", body=_pcm(),
            headers={"Host": f"127.0.0.1:{port}", "X-Ember": "1", "Content-Type": "application/json"},
        )
        reddedilen = baglanti.getresponse()
        assert reddedilen.status == 415
        reddedilen.read()

        baglanti.request("GET", "/nabiz", headers={"Host": f"127.0.0.1:{port}", "X-Ember": "1"})
        sonraki = baglanti.getresponse()
        assert sonraki.status == 200
        sonraki.read()
    finally:
        baglanti.close()


def test_remote_nabiz_reports_phone_speech_readiness(sv):
    allow_remote_owner()
    _, _, n = req(sv[1], "GET", "/nabiz", headers=tailscale_headers())
    assert set(n["telefon_ses_metin"]) == {"hazir", "neden"}
    _, _, yerel = req(sv[1], "GET", "/nabiz")
    assert yerel["telefon_ses_metin"] is None


def test_local_telemetry_endpoint_returns_only_bounded_runtime_metrics(sv, monkeypatch):
    mod, port = sv
    monkeypatch.setattr(mod.CORE, "telemetry_status", lambda: {
        "service": {
            "supported": True, "running": True, "status": "running", "interval_seconds": 30,
            "last_sample_at": "2026-12-01T00:00:00Z", "sample_count": 12,
            "last_error": "private diagnostic detail",
            "latest_metrics": {
                "cpu_percent": 42.25,
                "memory": {"percent": 56.0, "available_gb": 1.25, "total_gb": 4.0},
                "process_memory": {"working_set_mb": 128.5, "private_mb": 96.25},
                "disk": {"free_gb": 100.0},
            },
        },
    })
    monkeypatch.setattr(mod.CORE, "resource_capacity_status", lambda: {
        "status": "normal", "max_parallel_subagents": 2,
        "reason": "within_measured_budget", "observed_at": "2026-12-01T00:00:00Z",
    })

    status, _, result = req(port, "GET", "/yerel/telemetri", headers={"X-Ember": "1"})

    assert status == 200
    assert result["metrics"] == {
        "cpu_percent": 42.25,
        "memory_percent": 56.0,
        "memory_available_gb": 1.25,
        "process_memory": {"working_set_mb": 128.5, "private_mb": 96.25},
    }
    assert result["resource_capacity"] == {
        "status": "normal", "max_parallel_subagents": 2, "reason": "within_measured_budget",
    }
    assert "last_error" not in result and "disk" not in result and "private diagnostic detail" not in json.dumps(result)


def test_local_telemetry_endpoint_rejects_missing_local_header_and_remote_owner(sv):
    allow_remote_owner()
    port = sv[1]
    assert req(port, "GET", "/yerel/telemetri")[0] == 403
    assert req(port, "GET", "/yerel/telemetri", headers=tailscale_headers())[0] == 403


def test_telefon_eylemi_sohbette_dugme_olayi_uretir_modele_gitmez(sv, monkeypatch):
    mod, port = sv
    monkeypatch.setattr(mod, "llm_akis", lambda *a, **k: (_ for _ in ()).throw(AssertionError("LLM çağrılmamalıydı")))
    allow_remote_owner()
    status, _, govde = req(port, "POST", "/sor", payload={"mesaj": "alarm kur 7:30"},
                           headers={"X-Ember": "1", "Content-Type": "application/json", **tailscale_headers()})
    assert status == 200
    assert b'"o": "eylem"' in govde and b"SET_ALARM" in govde and b"MINUTES=30" in govde


def test_pc_mesajinda_telefon_eylemi_dugme_uretmez(sv, monkeypatch):
    mod, port = sv
    monkeypatch.setattr(mod, "llm_akis", lambda *a, **k: (_ for _ in ()).throw(AssertionError("LLM çağrılmamalıydı")))
    status, _, govde = local_post(port, "/sor", {"mesaj": "müzik aç"})
    assert status == 200 and b'"o": "eylem"' not in govde and b"telefona" in govde
