# -*- coding: utf-8 -*-
"""Özel Tailscale erişimi ve PWA başlıkları için güvenlik testleri."""
from email.header import Header

import pytest

import remote_access
from uzak_erisim_yonet import serve_origin


def test_login_normalize_ve_rfc2047():
    encoded = str(Header("Sencer Güneş <sencer@example.com>", "utf-8"))
    # Header içindeki görünen ad kabul edilmez; Serve login alanı e-posta olmalıdır.
    assert remote_access.normalize_login(" SENCER@example.com ") == "sencer@example.com"
    assert remote_access.normalize_login("not-an-email") == ""
    assert remote_access.normalize_login("x@example.com\r\nInjected: yes") == ""
    assert remote_access.normalize_login("x" * 1025) == ""


def test_config_allowlist_origin_pinning_and_disable(tmp_path):
    target = tmp_path / "remote_access.json"
    remote_access.save_config("Owner@Example.com", target)
    assert remote_access.is_enabled(target)
    assert remote_access.is_allowed_login("owner@example.com", target)
    assert not remote_access.is_allowed_login("other@example.com", target)
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net", target)
    config = remote_access.load_config(target)
    assert config["origin"] == "https://ember-host.tailnet-name.ts.net"
    remote_access.disable_config(target)
    assert not remote_access.is_enabled(target)
    assert not remote_access.is_allowed_login("owner@example.com", target)


def test_gecersiz_serve_origin_kaydedilemez(tmp_path):
    target = tmp_path / "remote_access.json"
    with pytest.raises(ValueError):
        remote_access.save_config("owner@example.com", target, "http://ember.ts.net")
    with pytest.raises(ValueError):
        remote_access.save_config("owner@example.com", target, "https://attacker.example")
    assert not target.exists()


def test_tailscale_kimlik_ve_sabit_origin_gerekir(tmp_path):
    target = tmp_path / "remote_access.json"
    remote_access.save_config("owner@example.com", target)
    remote_access.set_allowed_origin("https://ember-host.tailnet-name.ts.net", target)
    good = {
        "Tailscale-User-Login": "owner@example.com",
        "Origin": "https://ember-host.tailnet-name.ts.net",
        "Sec-Fetch-Site": "same-origin",
    }
    assert remote_access.tailscale_request_allowed(good, "POST", "localhost:43210", target)
    assert not remote_access.tailscale_request_allowed({**good, "Origin": "https://other.tailnet-name.ts.net"}, "POST", "localhost:43210", target)
    assert not remote_access.tailscale_request_allowed({**good, "Sec-Fetch-Site": "cross-site"}, "POST", "localhost:43210", target)
    assert not remote_access.tailscale_request_allowed({**good, "Tailscale-User-Login": "other@example.com"}, "POST", "localhost:43210", target)
    assert not remote_access.tailscale_request_allowed({k: v for k, v in good.items() if not k.startswith("Tailscale-")}, "POST", "localhost:43210", target)


def test_tailscale_safe_get_without_origin_navigatione_izin_verir(tmp_path):
    target = tmp_path / "remote_access.json"
    remote_access.save_config("owner@example.com", target, "https://ember-host.tailnet-name.ts.net")
    headers = {"Tailscale-User-Login": "owner@example.com", "Sec-Fetch-Site": "none"}
    assert remote_access.tailscale_request_allowed(headers, "GET", "localhost:8765", target)
    assert not remote_access.tailscale_request_allowed({**headers, "Sec-Fetch-Site": "cross-site"}, "POST", "localhost:8765", target)


def test_loopback_host_random_port_kabul_dis_t_host_reddedilir():
    assert remote_access.local_host_allowed("127.0.0.1:43127")
    assert remote_access.local_host_allowed("localhost:8765")
    assert remote_access.local_host_allowed("[::1]:8765")
    assert not remote_access.local_host_allowed("192.168.1.8:8765")
    assert not remote_access.local_host_allowed("ember.ts.net")
    assert not remote_access.local_host_allowed("127.0.0.1:99999")


def test_serve_origin_parse_ve_yabanci_url_reddetme():
    status = "Available within your tailnet:\nhttps://ember-host.tailnet-name.ts.net\n|-- / proxy http://127.0.0.1:8765"
    assert serve_origin(status) == "https://ember-host.tailnet-name.ts.net"
    assert serve_origin("https://attacker.example") is None
    assert serve_origin("Serve not configured") is None


def test_ember_kurulumu_baska_serve_hizmetini_ezmez():
    import uzak_erisim_yonet as yonetici

    assert not yonetici.serve_conflicts_with_ember("No serve config")
    ember = "https://ember-host.tailnet-name.ts.net\n|-- / proxy http://127.0.0.1:8765"
    assert not yonetici.serve_conflicts_with_ember(ember)
    other = "https://other-host.tailnet-name.ts.net\n|-- / proxy http://127.0.0.1:3000"
    assert yonetici.serve_conflicts_with_ember(other)
    assert yonetici.serve_conflicts_with_ember("unexpected CLI output")


def test_ember_kurulumu_etkin_funnel_varken_durur():
    import uzak_erisim_yonet as yonetici

    assert yonetici.funnel_is_active("https://host.ts.net (Funnel on)")
    assert yonetici.funnel_is_active("Available on the internet")
    assert not yonetici.funnel_is_active("Funnel is not enabled")
    assert not yonetici.funnel_is_active("No serve config")


def test_uzak_erisim_kurulum_hatasi_serve_eslemesini_geri_alir(tmp_path, monkeypatch):
    import types
    import uzak_erisim_yonet as yonetici

    from types import SimpleNamespace
    monkeypatch.setattr(yonetici, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(yonetici, "find_tailscale", lambda: "tailscale.exe")
    monkeypatch.setattr(yonetici, "tailscale_status", lambda _exe: (True, "ok"))
    monkeypatch.setattr(yonetici, "serve_status", lambda _exe: "")
    monkeypatch.setattr(yonetici, "start_background", lambda: (True, True))
    monkeypatch.setattr(yonetici, "local_stop", lambda: True)
    monkeypatch.setattr(remote_access, "CONFIG_PATH", tmp_path / "data" / "remote_access.json")

    commands = []
    def fake_run(_exe, args, **_kwargs):
        commands.append(list(args))
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(yonetici, "run_cli", fake_run)

    # Serve komutu başarılı olsa da status'tan origin çıkarılamazsa erişim geri alınmalı.
    result = yonetici.setup("owner@example.com", False)
    assert result == 1
    assert ["serve", "--bg", "8765"] in commands
    assert ["serve", "--bg", "8765", "off"] in commands
    assert not remote_access.is_enabled()


def test_windows_startup_betigi_proje_kokune_gecer(tmp_path, monkeypatch):
    import uzak_erisim_yonet as yonetici

    root = tmp_path / "EMBER"
    (root / ".venv" / "Scripts").mkdir(parents=True)
    (root / ".venv" / "Scripts" / "pythonw.exe").write_bytes(b"test")
    (root / "app").mkdir()
    (root / "app" / "ember_arayuz.pyw").write_text("# test", encoding="utf-8")
    startup = tmp_path / "Startup" / "EMBER_Arka_Plan.cmd"
    monkeypatch.setattr(yonetici, "ROOT", root)
    monkeypatch.setattr(yonetici, "APP", root / "app")
    monkeypatch.setattr(yonetici, "startup_file", lambda: startup)

    result = yonetici.install_startup()
    content = result.read_text(encoding="utf-8")
    assert f'cd /d "{root}"' in content
    assert f'"{root / ".venv" / "Scripts" / "pythonw.exe"}"' in content
    assert "--arka-plan" in content


def test_tailscale_status_backend_state_eksikse_baglandi_saymaz(monkeypatch):
    import types
    import uzak_erisim_yonet as yonetici

    monkeypatch.setattr(yonetici, "run_cli", lambda *_a, **_k: types.SimpleNamespace(
        returncode=0, stdout='{}', stderr=''))
    ok, detail = yonetici.tailscale_status("tailscale.exe")
    assert not ok and "doğrulanamadı" in detail

    monkeypatch.setattr(yonetici, "run_cli", lambda *_a, **_k: types.SimpleNamespace(
        returncode=0, stdout='{"BackendState":"Running"}', stderr=''))
    ok, detail = yonetici.tailscale_status("tailscale.exe")
    assert ok and "çalışıyor" in detail


def test_durdur_masaustu_oturumunu_kapatmadan_uzak_erisim_kapatir(tmp_path, monkeypatch):
    import types
    import uzak_erisim_yonet as yonetici

    from types import SimpleNamespace
    monkeypatch.setattr(yonetici, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(yonetici, "find_tailscale", lambda: "tailscale.exe")
    monkeypatch.setattr(yonetici, "run_cli", lambda *_a, **_k: types.SimpleNamespace(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr(yonetici, "remove_startup", lambda: True)
    monkeypatch.setattr(yonetici, "local_health", lambda: {"arka_plan": False})
    called = []
    monkeypatch.setattr(yonetici, "local_stop", lambda: called.append(True) or True)
    monkeypatch.setattr(remote_access, "CONFIG_PATH", tmp_path / "data" / "remote_access.json")
    remote_access.save_config("owner@example.com", remote_access.CONFIG_PATH, "https://ember-host.tailnet-name.ts.net")

    # GUI modu açıkken stop, yerel sunucuyu kapatmamalı.
    result = yonetici.stop()
    assert result == 0
    assert not called
    assert not remote_access.is_enabled(remote_access.CONFIG_PATH)


def test_local_health_statusu_desktop_nabzini_degistirmez(monkeypatch):
    import json
    import uzak_erisim_yonet as yonetici

    class Response:
        def __enter__(self): return self
        def __exit__(self, *_a): return False
        def read(self): return json.dumps({
            "anahtar": True, "aktif": False, "mikrofon": "devre_disi",
            "uzak_erisim": True, "yonetim_yerel": True, "arka_plan": True,
        }).encode("utf-8")
    seen = []
    monkeypatch.setattr(yonetici.urllib.request, "urlopen", lambda url, timeout: seen.append(url) or Response())
    assert yonetici.local_health()["arka_plan"] is True
    assert seen and "?yonetici=1" in seen[0]


def test_healthcheck_baska_http_servisini_ember_sanmaz(monkeypatch):
    import json
    import uzak_erisim_yonet as yonetici

    class Response:
        def __enter__(self): return self
        def __exit__(self, *_a): return False
        def read(self): return json.dumps({"ok": True}).encode("utf-8")
    monkeypatch.setattr(yonetici.urllib.request, "urlopen", lambda *_a, **_k: Response())
    assert yonetici.local_health() is None


def test_kurulum_auto_start_hayir_eski_startup_kaydini_kaldirir(tmp_path, monkeypatch):
    import types
    import uzak_erisim_yonet as yonetici

    monkeypatch.setattr(yonetici, "os", __import__("types").SimpleNamespace(name="nt"))
    monkeypatch.setattr(yonetici, "find_tailscale", lambda: "tailscale.exe")
    monkeypatch.setattr(yonetici, "tailscale_status", lambda _exe: (True, "ok"))
    monkeypatch.setattr(yonetici, "serve_status", lambda _exe: "https://ember-host.tailnet-name.ts.net\n|-- / proxy http://127.0.0.1:8765")
    monkeypatch.setattr(yonetici, "start_background", lambda: (True, False))
    monkeypatch.setattr(yonetici, "run_cli", lambda *_a, **_k: types.SimpleNamespace(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr(remote_access, "CONFIG_PATH", tmp_path / "data" / "remote_access.json")
    removed = []
    monkeypatch.setattr(yonetici, "remove_startup", lambda: removed.append(True) or True)
    installed = []
    monkeypatch.setattr(yonetici, "install_startup", lambda: installed.append(True))

    assert yonetici.setup("owner@example.com", False) == 0
    assert removed and not installed
    assert remote_access.load_config()["origin"] == "https://ember-host.tailnet-name.ts.net"


def test_arka_plan_baska_servis_portunu_ember_diye_paylasmaz(monkeypatch):
    import uzak_erisim_yonet as yonetici

    monkeypatch.setattr(yonetici, "local_health", lambda: None)
    monkeypatch.setattr(yonetici, "local_port_in_use", lambda: True)
    with pytest.raises(RuntimeError, match="başka servisi dış erişime açmamak"):
        yonetici.start_background()
