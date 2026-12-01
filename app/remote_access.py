# -*- coding: utf-8 -*-
"""EMBER özel uzak erişim politikası.

Uzak HTTP erişimi yalnızca Tailscale Serve kimlik başlığını taşıyan ve
kullanıcının yerel izin listesinde bulunan kullanıcılar için kabul edilir.
Backend yalnızca 127.0.0.1 üzerinde dinlemelidir; Tailscale Serve kimlik
başlıklarının güvenilirliği bu loopback sınırına dayanır.
"""
from __future__ import annotations

from email.header import decode_header, make_header
import json
import ipaddress
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "data" / "remote_access.json"
SCHEMA_VERSION = 1
_LOGIN_RE = re.compile(r"^[^@\s]{1,128}@[^@\s]{1,190}$")


def normalize_login(value: str | None) -> str:
    """Tailscale'in RFC2047 kodlamalı kimlik başlığını güvenli biçimde normalize et."""
    if not isinstance(value, str):
        return ""
    raw = value.strip()
    if not raw or len(raw) > 1024:
        return ""
    try:
        raw = str(make_header(decode_header(raw)))
    except (TypeError, ValueError, LookupError):
        return ""
    raw = raw.strip().casefold()
    return raw if _LOGIN_RE.fullmatch(raw) else ""


def default_config() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "enabled": False,
        "provider": "tailscale_serve",
        "allowed_logins": [],
        "origin": None,
        "created_at": None,
    }


def load_config(path: Path | str | None = None) -> dict:
    target = Path(path) if path is not None else CONFIG_PATH
    if not target.is_file():
        return default_config()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return default_config()
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        return default_config()
    logins = data.get("allowed_logins", [])
    if not isinstance(logins, list):
        return default_config()
    cleaned = sorted({n for item in logins if (n := normalize_login(item))})
    return {
        "schema_version": SCHEMA_VERSION,
        "enabled": data.get("enabled") is True,
        "provider": "tailscale_serve",
        "allowed_logins": cleaned[:10],
        "origin": data.get("origin") if valid_tailscale_origin(data.get("origin")) else None,
        "created_at": data.get("created_at") if isinstance(data.get("created_at"), str) else None,
    }


def is_enabled(path: Path | str | None = None) -> bool:
    config = load_config(path)
    return config["enabled"] and bool(config["allowed_logins"])


def is_allowed_login(value: str | None, path: Path | str | None = None) -> bool:
    login = normalize_login(value)
    if not login:
        return False
    config = load_config(path)
    return config["enabled"] and login in config["allowed_logins"]


def save_config(login: str, path: Path | str | None = None, origin: str | None = None) -> Path:
    """Tek bir tailnet kimliğine izin ver; dosyayı atomik biçimde yaz."""
    normalized = normalize_login(login)
    if not normalized:
        raise ValueError("Tailscale giriş kimliği geçerli bir e-posta adresi olmalı.")
    pinned_origin = normalize_tailscale_origin(origin) if origin else None
    if origin and not pinned_origin:
        raise ValueError("Tailscale Serve adresi geçersiz.")
    target = Path(path) if path is not None else CONFIG_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    from datetime import datetime, timezone
    data = {
        "schema_version": SCHEMA_VERSION,
        "enabled": True,
        "provider": "tailscale_serve",
        "allowed_logins": [normalized],
        "origin": pinned_origin,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    fd, temp_name = tempfile.mkstemp(prefix=".remote_access_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
    return target


def disable_config(path: Path | str | None = None) -> None:
    target = Path(path) if path is not None else CONFIG_PATH
    current = load_config(target)
    current["enabled"] = False
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, target)


def has_tailscale_identity(headers) -> bool:
    """Sadece login değil, boş/yan kimlik başlıklarını da remote teşebbüsü say."""
    return any(headers.get(name) is not None for name in (
        "Tailscale-User-Login",
        "Tailscale-User-Name",
        "Tailscale-User-Profile-Pic",
        "Tailscale-App-Capabilities",
    ))


def _host_name(host: str | None) -> str:
    if not isinstance(host, str) or not host.strip():
        return ""
    try:
        return (urlsplit("//" + host.strip()).hostname or "").rstrip(".").casefold()
    except ValueError:
        return ""


def is_tailscale_host(host: str | None) -> bool:
    name = _host_name(host)
    return bool(name and name.endswith(".ts.net"))


def normalize_tailscale_origin(value: str | None) -> str | None:
    """Tailscale Serve için yalnızca HTTPS *.ts.net origin kabul et."""
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        return None
    try:
        parsed = urlsplit(value.strip())
        if parsed.scheme.casefold() != "https" or not parsed.hostname:
            return None
        if parsed.username or parsed.password or parsed.port not in (None, 443):
            return None
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            return None
        host = parsed.hostname.rstrip(".").casefold()
        if not host.endswith(".ts.net") or host == "ts.net":
            return None
        return f"https://{host}"
    except ValueError:
        return None


def valid_tailscale_origin(origin: str | None, request_host: str | None = None,
                           expected_origin: str | None = None) -> bool:
    normalized = normalize_tailscale_origin(origin)
    if not normalized:
        return False
    if expected_origin and normalized != normalize_tailscale_origin(expected_origin):
        return False
    req_host = _host_name(request_host)
    origin_host = urlsplit(normalized).hostname or ""
    if req_host.endswith(".ts.net") and req_host != origin_host:
        return False
    return True


def tailscale_request_allowed(headers, method: str, request_host: str | None = None,
                               path: Path | str | None = None) -> bool:
    """Serve kimliği + origin/fetch-metadata denetimi.

    Serve, istemcinin aynı adlı başlıklarını silip doğrulanmış kullanıcı başlıklarını
    ekler. Backend loopback'e bağlı olduğundan bu başlıklar yalnızca Serve arkasında
    güvenilir kabul edilir.
    """
    if not has_tailscale_identity(headers):
        return False
    login = headers.get("Tailscale-User-Login")
    if not is_allowed_login(login, path):
        return False
    fetch_site = (headers.get("Sec-Fetch-Site") or "").strip().casefold()
    origin = headers.get("Origin")
    method = (method or "GET").upper()
    expected_origin = load_config(path).get("origin")
    # Uzak uç nokta, Serve origin'i sabitlenmeden açılmaz.
    if not expected_origin:
        return False
    if method in {"POST", "PUT", "PATCH", "DELETE"}:
        if fetch_site == "cross-site":
            return False
        return valid_tailscale_origin(origin, request_host, expected_origin)
    if origin:
        return valid_tailscale_origin(origin, request_host, expected_origin)
    # İlk sayfa navigasyonunda Origin bulunmayabilir; kimlik doğrulaması zorunlu.
    return method in {"GET", "HEAD"} and fetch_site in {"", "none", "same-origin", "same-site"}


def set_allowed_origin(origin: str, path: Path | str | None = None) -> Path:
    """Serve adresini sabitle; uzak tarayıcı istekleri yalnızca bu origin'den kabul edilir."""
    normalized = normalize_tailscale_origin(origin)
    if not normalized:
        raise ValueError("Tailscale Serve origin'i geçersiz.")
    target = Path(path) if path is not None else CONFIG_PATH
    current = load_config(target)
    if not current["enabled"] or not current["allowed_logins"]:
        raise RuntimeError("Önce izinli Tailscale kullanıcısı tanımlanmalı.")
    current["origin"] = normalized
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".remote_access_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(current, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
    return target


def local_host_allowed(host: str | None) -> bool:
    """Yalnızca loopback Host kabul et; testler/dinamik yerel portlar da desteklenir."""
    if not isinstance(host, str) or not host.strip() or len(host) > 255:
        return False
    try:
        parsed = urlsplit("//" + host.strip())
        if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            return False
        name = (parsed.hostname or "").casefold()
        if name == "localhost":
            loopback = True
        else:
            try:
                loopback = ipaddress.ip_address(name).is_loopback
            except ValueError:
                loopback = False
        return loopback and (parsed.port is None or 1 <= parsed.port <= 65535)
    except ValueError:
        return False
