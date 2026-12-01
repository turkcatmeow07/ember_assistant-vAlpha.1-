# -*- coding: utf-8 -*-
"""Windows'ta EMBER için özel Tailscale erişimini kurar/yönetir.

Bu araç Tailscale Funnel kullanmaz. Yalnızca tailnet içinde çalışan Tailscale Serve
kullanılır. Uygulama backend'i 127.0.0.1:8765 üzerinde kalır.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
CONFIG = APP / "data" / "remote_access.json"
STARTUP_NAME = "EMBER_Arka_Plan.cmd"
APP_URL = "http://127.0.0.1:8765"

sys.path.insert(0, str(APP))
import remote_access  # noqa: E402


def find_tailscale() -> str | None:
    found = shutil.which("tailscale")
    if found:
        return found
    candidates = []
    for env_name in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        base = os.environ.get(env_name)
        if base:
            candidates.append(Path(base) / "Tailscale" / "tailscale.exe")
    candidates.extend((Path(r"C:\Program Files\Tailscale\tailscale.exe"),
                       Path(r"C:\Program Files (x86)\Tailscale\tailscale.exe")))
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def run_cli(exe: str, args: list[str], timeout: int = 30, capture: bool = True):
    return subprocess.run(
        [exe, *args],
        capture_output=capture,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def startup_file() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / STARTUP_NAME


def install_startup() -> Path:
    shortcut = startup_file()
    pythonw = ROOT / ".venv" / "Scripts" / "pythonw.exe"
    script = APP / "ember_arayuz.pyw"
    if shortcut is None:
        raise RuntimeError("Windows başlangıç klasörü bulunamadı (APPDATA yok).")
    if not pythonw.is_file() or not script.is_file():
        raise RuntimeError(".venv\\Scripts\\pythonw.exe veya app\\ember_arayuz.pyw bulunamadı.")
    shortcut.parent.mkdir(parents=True, exist_ok=True)
    # Başlangıç klasörünün çalışma dizini belirsizdir; uygulamayı proje kökünden aç.
    content = (
        "@echo off\r\n"
        f'cd /d "{ROOT}"\r\n'
        f'start "" "{pythonw}" "{script}" --arka-plan\r\n'
    )
    shortcut.write_text(content, encoding="utf-8")
    return shortcut


def remove_startup() -> bool:
    path = startup_file()
    if path and path.exists():
        path.unlink()
        return True
    return False


def local_health(timeout: float = 1.0) -> dict | None:
    try:
        # Yönetim sağlık sorgusu, gerçek masaüstü UI nabzı gibi sayılmamalı.
        with urllib.request.urlopen(APP_URL + "/nabiz?yonetici=1", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
            # Port 8765'te rastgele başka bir HTTP servisini Ember sanıp Serve'e bağlama.
            required = {"anahtar", "aktif", "mikrofon", "uzak_erisim", "yonetim_yerel", "arka_plan"}
            if not isinstance(data, dict) or not required.issubset(data):
                return None
            if data.get("yonetim_yerel") is not True or not isinstance(data.get("arka_plan"), bool):
                return None
            return data
    except (OSError, ValueError, urllib.error.URLError):
        return None


def local_stop(timeout: float = 2.0) -> bool:
    request = urllib.request.Request(
        APP_URL + "/yerel/kapat",
        data=b"{}",
        headers={"Content-Type": "application/json", "X-Ember": "1", "Origin": APP_URL},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def local_port_in_use() -> bool:
    """8765 portu doluysa başka servisi yanlışlıkla Ember diye açığa çıkarma."""
    try:
        with socket.create_connection(("127.0.0.1", 8765), timeout=0.35):
            return True
    except OSError:
        return False


def start_background(wait_seconds: float = 35.0) -> tuple[bool, bool]:
    """Return (ready, started_by_this_call)."""
    if local_health():
        return True, False
    if local_port_in_use():
        raise RuntimeError("127.0.0.1:8765 portu dolu ancak çalışan servis EMBER olarak doğrulanamadı; başka servisi dış erişime açmamak için kurulum durduruldu.")
    pythonw = ROOT / ".venv" / "Scripts" / "pythonw.exe"
    script = APP / "ember_arayuz.pyw"
    if os.name != "nt":
        raise RuntimeError("Arka plan başlatıcısı Windows için tasarlandı.")
    if not pythonw.is_file():
        raise RuntimeError("Python ortamı eksik. Önce KURULUM.bat çalıştırılmalı.")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen([str(pythonw), str(script), "--arka-plan"], cwd=str(ROOT),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        if local_health(timeout=1.0):
            return True, True
        time.sleep(0.5)
    return False, True


def tailscale_status(exe: str) -> tuple[bool, str]:
    try:
        result = run_cli(exe, ["status", "--json"], timeout=12)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    if result.returncode != 0:
        return False, ((result.stderr or result.stdout or "Tailscale durum sorgusu başarısız.").strip())
    try:
        state = json.loads(result.stdout or "{}")
    except json.JSONDecodeError:
        return False, "Tailscale durum çıktısı JSON olarak okunamadı."
    backend = str(state.get("BackendState", "")).strip().casefold()
    # Eksik/bozuk durum şemasını bağlı kabul etme; erişimi fail-closed tut.
    if backend != "running":
        shown = backend or "bilinmiyor"
        return False, f"Tailscale bağlı değil veya durum doğrulanamadı (BackendState: {shown})."
    return True, "Tailscale çalışıyor ve oturum açılmış."


def serve_status(exe: str) -> str:
    try:
        result = run_cli(exe, ["serve", "status"], timeout=12)
        return ((result.stdout or "") + (result.stderr or "")).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Serve durumu okunamadı: {exc}"


def serve_origin(status_text: str) -> str | None:
    """Tailscale Serve metin çıktısından tam *.ts.net HTTPS origin çıkar."""
    match = re.search(r"https://[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.ts\.net", status_text or "", re.IGNORECASE)
    return match.group(0).rstrip("/") if match else None


def funnel_status(exe: str) -> str:
    try:
        result = run_cli(exe, ["funnel", "status"], timeout=12)
        return ((result.stdout or "") + (result.stderr or "")).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Funnel durumu okunamadı: {exc}"


def funnel_is_active(status_text: str) -> bool:
    """Varsayılan Serve HTTPS portunu etkileyebilecek etkin Funnel'ı saptar."""
    text = (status_text or "").casefold()
    return bool(re.search(r"\bfunnel\s+on\b|available on the internet", text))


def serve_conflicts_with_ember(status_text: str) -> bool:
    """Mevcut başka Serve hizmetinin kök rotasını ezmeden önce kurulumdan vazgeç."""
    text = (status_text or "").strip()
    if not text:
        return False
    lower = text.casefold()
    empty_markers = ("no serve config", "no serve configuration", "not serving", "serve is not enabled")
    if any(marker in lower for marker in empty_markers):
        return False
    if not serve_origin(text):
        # Tanınmayan/bozuk status çıktısını boş yapılandırma sanma.
        return True
    return not bool(re.search(r"https?://(?:127\.0\.0\.1|localhost):8765\b", text, re.IGNORECASE))


def setup(login: str | None, auto_start: bool | None) -> int:
    if os.name != "nt":
        print("Bu kurulum betiği Windows içindir.")
        return 2
    exe = find_tailscale()
    if not exe:
        print("Tailscale bulunamadı. Windows uygulamasını kurup aynı hesapla oturum aç:")
        print("https://tailscale.com/download/windows")
        return 2
    connected, detail = tailscale_status(exe)
    if not connected:
        print("Tailscale hazır değil:", detail)
        print("Önce bilgisayardaki Tailscale uygulamasında oturum aç.")
        return 2

    existing_serve = serve_status(exe)
    if serve_conflicts_with_ember(existing_serve):
        print("Tailscale Serve üzerinde başka veya tanınmayan bir hizmet yapılandırılmış.")
        print("Mevcut Serve rotasını bozmamak için EMBER kurulumu durduruldu.")
        print("Önce `tailscale serve status` çıktısını incele; mevcut hizmeti kaldırmadan devam etme.")
        return 2
    existing_funnel = funnel_status(exe)
    if funnel_is_active(existing_funnel):
        print("Tailscale Funnel etkin görünüyor. Varsayılan HTTPS portundaki mevcut yayını değiştirmemek için kurulum durduruldu.")
        print("Funnel hizmetini bilinçli olarak kapatıp `tailscale funnel status` ile doğruladıktan sonra yeniden dene.")
        return 2

    if login is None:
        print("Telefon ve bilgisayarda kullanacağın Tailscale hesabının giriş e-postası gerekir.")
        try:
            login = input("Tailscale hesap e-postası: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nİptal edildi.")
            return 130
    try:
        # Daha önce yapılandırılmış Serve origin'ini mümkünse koru; erişim adresi
        # yeniden kaydedilmeden önce kısa bir açık-origin penceresi oluşturma.
        previous_origin = serve_origin(serve_status(exe))
        config_path = remote_access.save_config(login, origin=previous_origin)
    except ValueError as exc:
        print("HATA:", exc)
        return 2

    ready, started_here = False, False
    serve_configured = False
    try:
        ready, started_here = start_background()
        if not ready:
            raise RuntimeError("EMBER arka plan sunucusu 35 saniye içinde hazır olmadı. app/data/arayuz.log dosyasını kontrol et.")
        print("EMBER yerel sunucusu hazır: 127.0.0.1:8765")
        print("Özel Tailscale HTTPS paylaşımı yapılandırılıyor. Funnel kullanılmıyor.")
        result = run_cli(exe, ["serve", "--bg", "8765"], timeout=45, capture=False)
        if result.returncode != 0:
            raise RuntimeError(f"tailscale serve başarısız (çıkış kodu {result.returncode}). HTTPS/MagicDNS onayını kontrol et.")
        serve_configured = True
        status = serve_status(exe)
        origin = serve_origin(status)
        if not origin:
            raise RuntimeError("Tailscale Serve HTTPS adresi doğrulanamadı. `tailscale serve status` çıktısını kontrol et.")
        remote_access.set_allowed_origin(origin)
        if auto_start is None:
            try:
                answer = input("Windows oturum açıldığında Ember arka planda otomatik başlasın mı? [E/h]: ").strip().casefold()
            except (EOFError, KeyboardInterrupt):
                answer = "h"
            auto_start = answer in {"", "e", "evet", "y", "yes"}
        if auto_start:
            startup = install_startup()
            print("Otomatik başlatma eklendi:", startup)
        else:
            removed_startup = remove_startup()
            print("Otomatik başlatma:", "önceki kayıt kaldırıldı" if removed_startup else "kapalı")
        print("\nKURULUM TAMAMLANDI")
        print("İzin verilen Tailscale kimliği:", remote_access.normalize_login(login))
        print("\nTelefon adresi: " + origin)
        print("\nServe durumu:\n" + status)
        print("\nFunnel durumu (EMBER tarafından kullanılmaz):\n" + funnel_status(exe))
        print("Telefonuna Tailscale uygulamasını kur, aynı hesapla bağlan ve yukarıdaki telefon adresini aç.")
        print("Tarayıcı menüsünden 'Ana ekrana ekle' seçeneğiyle EMBER'i uygulama gibi kurabilirsin.")
        print("Tailscale'in HTTPS/MagicDNS özelliği etkin değilse ilk Serve kurulumunda onay sayfasını tamamla.")
        print("Bilgisayar açık, uyanık, internete bağlı ve Tailscale çalışır durumda olmalıdır.")
        return 0
    except Exception as exc:
        # Kurulumun ortasında (ör. origin doğrulaması veya Startup kaydı) hata olursa
        # Serve uç noktasını da geri al. Sadece uygulama allowlist'ini kapatmak yetmez.
        if serve_configured and exe:
            try:
                rollback = run_cli(exe, ["serve", "--bg", "8765", "off"], timeout=20)
                if rollback.returncode != 0:
                    print("Serve geri alma notu:", (rollback.stderr or rollback.stdout or "").strip())
            except (OSError, subprocess.TimeoutExpired) as rollback_error:
                print("Serve geri alma hatası:", rollback_error)
        remote_access.disable_config()
        if started_here:
            local_stop()
        print("HATA:", exc)
        print("Uzak erişim güvenli biçimde etkinleştirilmedi. Yerel Ember kullanılabilir.")
        return 1


def status() -> int:
    print("EMBER yerel sunucu:", "çalışıyor" if local_health() else "çalışmıyor")
    config = remote_access.load_config()
    print("EMBER Tailscale erişimi:", "etkin" if remote_access.is_enabled() else "kapalı")
    if config["allowed_logins"]:
        print("İzinli kimlik:", ", ".join(config["allowed_logins"]))
    exe = find_tailscale()
    if not exe:
        print("Tailscale CLI bulunamadı.")
        return 1
    connected, detail = tailscale_status(exe)
    print("Tailscale:", detail)
    print("\nTailscale Serve:\n" + serve_status(exe))
    print("\nTailscale Funnel:\n" + funnel_status(exe))
    return 0 if connected else 1


def stop() -> int:
    if os.name != "nt":
        print("Bu durdurma aracı Windows içindir.")
        return 2
    exe = find_tailscale()
    if exe:
        # Yalnızca EMBER'in Serve port eşlemesini kaldır; tüm Serve/Funnel yapılandırmasını sıfırlama.
        try:
            result = run_cli(exe, ["serve", "--bg", "8765", "off"], timeout=20)
            if result.returncode != 0:
                print("Serve kapatma notu:", (result.stderr or result.stdout).strip())
        except (OSError, subprocess.TimeoutExpired) as exc:
            print("Serve kapatma hatası:", exc)
    remote_access.disable_config()
    removed = remove_startup()
    # Kullanıcı hâlihazırda masaüstü GUI'sini kullanıyorsa yalnızca uzak yolu kapat;
    # yerel pencereyi ve sohbet oturumunu öldürme. Yalnızca gizli arka plan host'unu durdur.
    health = local_health()
    stopped = local_stop() if health and health.get("arka_plan") is True else False
    print("EMBER uzak erişimi devre dışı bırakıldı.")
    print("Başlangıç girdisi kaldırıldı:", "evet" if removed else "zaten yok")
    if health and health.get("arka_plan") is not True:
        print("Masaüstü Ember oturumu açık; yerel pencere kapatılmadı.")
    else:
        print("Yerel arka plan süreci kapatma isteği:", "gönderildi" if stopped else "sunucu çalışmıyor veya yanıt vermiyor")
    if not exe:
        print("UYARI: Tailscale CLI bulunamadı; uygulama erişimi kapatıldı ancak Serve eşlemesi Tailscale tarafında ayrıca kontrol edilmeli.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="EMBER özel telefon/uzak erişim yöneticisi")
    sub = parser.add_subparsers(dest="command", required=True)
    p_setup = sub.add_parser("kur", help="Tailscale Serve ve Ember arka plan erişimini kur")
    p_setup.add_argument("--login", help="Önceden bilinen Tailscale giriş e-postası")
    p_setup.add_argument("--auto-start", choices=("evet", "hayir"), help="Windows oturum açılışında başlat")
    sub.add_parser("durum", help="Yerel sunucu, Tailscale Serve ve Funnel durumunu göster")
    sub.add_parser("durdur", help="EMBER Serve eşlemesini, izin kaydını ve başlangıç girdisini kaldır")
    args = parser.parse_args()
    if args.command == "kur":
        auto = None if args.auto_start is None else args.auto_start == "evet"
        return setup(args.login, auto)
    if args.command == "durum":
        return status()
    if args.command == "durdur":
        return stop()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
