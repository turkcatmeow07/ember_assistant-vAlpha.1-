# -*- coding: utf-8 -*-
"""Süreç içi LLM istek sayacı; sağlayıcı limitini tahmin etmez.

Yalnız model HTTP denemelerinin kimliksiz üst verisini tutar. İstek gövdesi,
anahtar, adres ve yanıt saklanmaz. Kota bilgisi kaynağı yoksa kalan kota bilinmez.
"""
from __future__ import annotations

from collections import deque
import hashlib
import re
import threading
import time
import uuid
from typing import Any

PENCERELER = {"dakika": 60.0, "saat": 3600.0, "gun": 86400.0}
MAX_SAGLAYICI = 128
MAX_ISTEK_KAYDI = 4096
MAX_ETKIN_ISTEK = 512
_ETIKET = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/ +@-]{0,79}$")
_SIR_IZI = re.compile(r"(?i)(api[_ -]?key|secret|token|bearer|sk-[A-Za-z0-9]{8,}|AIza[A-Za-z0-9_-]{15,})")
_KILIT = threading.RLock()
_SAGLAYICILAR: dict[str, dict[str, Any]] = {}
_ETKIN: dict[str, tuple[str, dict[str, Any]]] = {}


def _kimlik(provider_id: Any) -> str:
    raw = str(provider_id or "").strip()
    if not raw:
        return "unknown"
    return hashlib.sha256(raw.encode("utf-8", errors="replace")).hexdigest()


def _etiket(value: Any, fallback: str) -> str:
    text = str(value or "").strip()
    if len(text) <= 80 and _ETIKET.fullmatch(text) and not _SIR_IZI.search(text):
        return text
    return fallback


def _satir(provider_id: Any, provider: Any) -> tuple[str, dict[str, Any]] | tuple[str, None]:
    key = _kimlik(provider_id)
    row = _SAGLAYICILAR.get(key)
    if row is not None:
        label = _etiket(provider, row["provider"])
        if label != row["provider"] and label != "Bilinmeyen sağlayıcı":
            row["provider"] = label
        return key, row
    if len(_SAGLAYICILAR) >= MAX_SAGLAYICI:
        idle = [(item["last_seen"], old_key) for old_key, item in _SAGLAYICILAR.items()
                if not item["in_flight"]]
        if not idle:
            return key, None
        _, oldest = min(idle)
        _SAGLAYICILAR.pop(oldest, None)
    row = {
        "provider": _etiket(provider, "Bilinmeyen sağlayıcı"),
        "samples": deque(maxlen=MAX_ISTEK_KAYDI),
        "requests_total": 0, "success_total": 0, "error_total": 0,
        "rate_limited_total": 0, "in_flight": 0, "last_status": None,
        "last_seen": time.monotonic(), "tam_sayim_bitis": 0.0,
    }
    _SAGLAYICILAR[key] = row
    return key, row


def istek_baslat(provider_id: Any, provider: Any = "") -> str | None:
    """Gerçek model HTTP isteği başlarken sayacı artır; izlenemiyorsa None döndür."""
    with _KILIT:
        if len(_ETKIN) >= MAX_ETKIN_ISTEK:
            return None
        key, row = _satir(provider_id, provider)
        if row is None:
            return None
        token = uuid.uuid4().hex
        now = time.monotonic()
        row["requests_total"] += 1
        row["in_flight"] += 1
        row["last_seen"] = now
        sample = {"at": now, "status": None}
        if len(row["samples"]) >= MAX_ISTEK_KAYDI:
            dropped = row["samples"].popleft()
            if now - dropped["at"] <= PENCERELER["gun"]:
                row["tam_sayim_bitis"] = max(row["tam_sayim_bitis"],
                                              dropped["at"] + PENCERELER["gun"])
        row["samples"].append(sample)
        _ETKIN[token] = (key, sample)
        return token


def istek_bitir(token: str | None, http_status: Any) -> None:
    """Denemeyi tek sefer kapat; yalnız sınırlı HTTP durum kodlarını sakla."""
    if not isinstance(token, str):
        return
    try:
        status = int(http_status)
    except (TypeError, ValueError, OverflowError):
        status = 0
    if status < 0 or status > 599:
        status = 0
    now = time.monotonic()
    with _KILIT:
        active = _ETKIN.pop(token, None)
        if active is None:
            return
        key, sample = active
        row = _SAGLAYICILAR.get(key)
        if row is None:
            return
        row["in_flight"] = max(0, row["in_flight"] - 1)
        row["last_status"] = status
        row["last_seen"] = now
        if status == 429:
            row["rate_limited_total"] += 1
        elif 200 <= status < 400:
            row["success_total"] += 1
        else:
            row["error_total"] += 1
        sample["status"] = status


def gorunum(provider_id: Any) -> dict[str, Any]:
    """Yerel panel için son istek gözlemi; sağlayıcı kotası bilinmiyorsa None kalır."""
    key = _kimlik(provider_id)
    now = time.monotonic()
    with _KILIT:
        row = _SAGLAYICILAR.get(key)
        if row is None:
            return {
                "izleniyor": True, "istek_dakika": 0, "istek_saat": 0,
                "istek_gun": 0, "429_saat": 0, "etkin": 0,
                "son_http": None, "tam_sayim": True,
                "kalan": None, "kota_kaynagi": "bilinmiyor",
            }
        samples = list(row["samples"])
        def count(window: float, *, rate_limited: bool = False) -> int:
            return sum(1 for sample in samples if now - sample["at"] <= window
                       and (not rate_limited or sample["status"] == 429))
        return {
            "izleniyor": True,
            "istek_dakika": count(PENCERELER["dakika"]),
            "istek_saat": count(PENCERELER["saat"]),
            "istek_gun": count(PENCERELER["gun"]),
            "429_saat": count(PENCERELER["saat"], rate_limited=True),
            "etkin": int(row["in_flight"]), "son_http": row["last_status"],
            "tam_sayim": now >= row["tam_sayim_bitis"],
            "kalan": None, "kota_kaynagi": "bilinmiyor",
        }


def sifirla_test_icin() -> None:
    """Yalnız testlerin süreç içi sayaçlarını temizle."""
    with _KILIT:
        _ETKIN.clear()
        _SAGLAYICILAR.clear()
