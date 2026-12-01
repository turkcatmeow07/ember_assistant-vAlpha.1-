# -*- coding: utf-8 -*-
"""Yerel, tek kullanımlık ve içeriksiz audit'li LLM veri gönderim onayı.

İstek gövdesi yalnızca süreç belleğinde ve en çok iki dakika tutulur. Audit'e
sağlayıcı/model kimliği, durum ve uzunluk üst verisi dışında içerik yazılmaz.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
import re
import threading
import time
import uuid
from typing import Any, Callable
from urllib.parse import urlsplit

from cekirdek import CORE
from cekirdek.event_bus import Event

BEKLEME_SANIYE = 120
MAX_BEKLEYEN = 20
MAX_TARIHCE = 200
MAX_ISTEK_KARAKTER = 32_000
_ID = re.compile(r"^[a-f0-9]{32}$")
_KILIT = threading.RLock()
_ONAYLAR: dict[str, dict[str, Any]] = {}


class VeriOnayHatasi(ValueError):
    """İstek reddedildi, süresi doldu veya daha önce tüketildi."""


class VeriOnayDenetimHatasi(RuntimeError):
    """Denetim kaydı yazılamadı; sağlayıcıya istek gönderilmemeli."""


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


def _audit(tip: str, item: dict[str, Any], status: str, *, elapsed_ms: int | None = None) -> None:
    payload = {
        "approval_id": item["id"], "provider": item["provider"], "model": item["model"],
        "status": status, "requester": "user", "preview_chars": item["preview_chars"],
        "data_kind": item["data_kind"], "cost_class": item["cost_class"],
    }
    if elapsed_ms is not None:
        payload["elapsed_ms"] = max(0, min(120_000, int(elapsed_ms)))
    try:
        CORE.record_event(Event(
            event_id=uuid.uuid4().hex, event_type=tip, source="privacy_approval",
            occurred_at=_simdi().isoformat(timespec="seconds").replace("+00:00", "Z"),
            severity="warning" if status in {"rejected", "expired", "cancelled", "failed"} else "info",
            correlation_id=item["id"], payload=payload,
        ))
    except Exception as exc:  # noqa: BLE001 - audit başarısızsa dış çağrı kapalı kalır
        raise VeriOnayDenetimHatasi("Veri gönderim onayının denetim kaydı yazılamadı.") from exc


def _durum_olayi(item: dict[str, Any], status: str) -> None:
    _audit("privacy.transmission.finished", item, status)
    item["status"] = status
    item["signal"].set()


def _sure_dolanlari_kapat(now: float) -> None:
    for item in _ONAYLAR.values():
        if item["status"] == "pending" and item["expires_at_monotonic"] <= now:
            try:
                _durum_olayi(item, "expired")
            except VeriOnayDenetimHatasi:
                # Eski istek kesinlikle artık onaylanamasın; audit arızası sonraki
                # yeni isteğin de açılmasını engeller.
                item["status"] = "expired"
                item["signal"].set()
                raise


def _temizle_tarihce() -> None:
    terminal = [key for key, item in _ONAYLAR.items() if item["status"] != "pending"]
    for key in terminal[:-MAX_TARIHCE]:
        _ONAYLAR.pop(key, None)


def istek_ve_bekle(
    *, provider: str, model: str, endpoint: str, body: dict[str, Any],
    data_kind: str, cost_class: str = "unknown", cancel_event: threading.Event,
    notify: Callable[[dict[str, Any]], Any],
) -> str | None:
    """Önizlemeyi yerel istemciye göster ve karar gelene dek bekle.

    Onayda tek kullanımlık kimlik döner; ret/iptal/süre aşımında None. Bildirim
    gönderilemez ya da audit yazılamazsa onay isteği açılmaz.
    """
    if not isinstance(provider, str) or not provider.strip() or len(provider) > 160:
        raise VeriOnayHatasi("Sağlayıcı adı geçersiz.")
    if not isinstance(model, str) or not model.strip() or len(model) > 200:
        raise VeriOnayHatasi("Model adı geçersiz.")
    if not isinstance(endpoint, str) or len(endpoint) > 1000:
        raise VeriOnayHatasi("Sağlayıcı adresi önizlenemiyor.")
    if any(ord(char) < 32 or ord(char) == 127 for char in endpoint):
        raise VeriOnayHatasi("Sağlayıcı adresi güvenli biçimde önizlenemiyor.")
    try:
        parsed = urlsplit(endpoint)
        if (parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment):
            raise ValueError("gizli URL bileşeni")
    except (TypeError, ValueError) as exc:
        raise VeriOnayHatasi("Sağlayıcı adresi güvenli biçimde önizlenemiyor.") from exc
    if data_kind not in {"personal", "sensitive"}:
        raise VeriOnayHatasi("Veri türü geçersiz.")
    if cost_class not in {"free", "paid", "unknown"}:
        cost_class = "unknown"
    if not isinstance(body, dict):
        raise VeriOnayHatasi("İstek gövdesi önizlenemiyor.")
    try:
        encoded = json.dumps(body, ensure_ascii=False, allow_nan=False, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise VeriOnayHatasi("İstek gövdesi güvenli JSON değil.") from exc
    if len(encoded) > MAX_ISTEK_KARAKTER:
        raise VeriOnayHatasi("İstek gövdesi güvenli önizleme sınırını aşıyor; gönderim durduruldu.")
    if cancel_event is None or not hasattr(cancel_event, "is_set"):
        raise VeriOnayHatasi("İptal sinyali bulunamadı; gönderim durduruldu.")
    if not callable(notify):
        raise VeriOnayHatasi("Yerel onay ekranı kullanılamıyor; gönderim durduruldu.")

    now = time.monotonic()
    item = {
        "id": uuid.uuid4().hex, "provider": provider.strip(), "model": model.strip(),
        "endpoint": endpoint, "body": deepcopy(body), "preview_chars": len(encoded),
        "data_kind": data_kind, "cost_class": cost_class, "status": "pending",
        "created_at": _simdi(), "expires_at_monotonic": now + BEKLEME_SANIYE,
        "signal": threading.Event(),
    }
    with _KILIT:
        _sure_dolanlari_kapat(now)
        if sum(row["status"] == "pending" for row in _ONAYLAR.values()) >= MAX_BEKLEYEN:
            raise VeriOnayHatasi("Bekleyen veri onayı sınırına ulaşıldı.")
        _temizle_tarihce()
        _audit("privacy.transmission.pending", item, "pending")
        _ONAYLAR[item["id"]] = item

    preview = {
        "o": "veri_onayi", "id": item["id"], "provider": item["provider"],
        "model": item["model"], "endpoint": item["endpoint"],
        "body": deepcopy(item["body"]), "data_kind": item["data_kind"], "cost_class": item["cost_class"],
        "expires_in": BEKLEME_SANIYE,
    }
    try:
        try:
            notified = notify(preview)
        except Exception as exc:  # noqa: BLE001 - preview transportu gönderimin ön koşuludur
            with _KILIT:
                if item["status"] == "pending":
                    _durum_olayi(item, "cancelled")
            raise VeriOnayHatasi("Yerel onay önizlemesi gösterilemedi; gönderim durduruldu.") from exc
        if notified is False:
            with _KILIT:
                if item["status"] == "pending":
                    _durum_olayi(item, "cancelled")
            return None
        while True:
            notify_status = None
            decided = False
            result = None
            wait_seconds = 0.1
            with _KILIT:
                _sure_dolanlari_kapat(time.monotonic())
                if item["status"] != "pending":
                    decided = True
                    result = item["id"] if item["status"] == "approved" else None
                    if item["status"] in {"expired", "cancelled"}:
                        notify_status = item["status"]
                elif cancel_event.is_set():
                    _durum_olayi(item, "cancelled")
                    decided = True
                    notify_status = "cancelled"
                else:
                    kalan = item["expires_at_monotonic"] - time.monotonic()
                    wait_seconds = min(0.1, max(0.0, kalan))
                if not decided and wait_seconds <= 0:
                    _durum_olayi(item, "expired")
                    decided = True
                    notify_status = "expired"
            if notify_status:
                try:
                    notify({"o": "veri_onay_durum", "id": item["id"], "status": notify_status})
                except Exception:  # noqa: BLE001 - istemci ayrılmış olabilir; onay yine tüketilir
                    pass
            if decided:
                return result
            item["signal"].wait(wait_seconds)
    finally:
        # Ham içerik onay kararından sonra artık kuyrukta tutulmaz.
        with _KILIT:
            item["body"] = None
            item["endpoint"] = ""


def karar_ver(approval_id: str, *, approve: bool) -> dict[str, str]:
    if not isinstance(approval_id, str) or not _ID.fullmatch(approval_id):
        raise VeriOnayHatasi("Onay kimliği geçersiz.")
    if not isinstance(approve, bool):
        raise VeriOnayHatasi("Karar true/false olmalı.")
    with _KILIT:
        _sure_dolanlari_kapat(time.monotonic())
        item = _ONAYLAR.get(approval_id)
        if item is None or item["status"] != "pending":
            raise VeriOnayHatasi("Onay beklemede değil; süresi dolmuş veya daha önce kullanılmış olabilir.")
        status = "approved" if approve else "rejected"
        _audit("privacy.transmission.approved" if approve else "privacy.transmission.rejected", item, status)
        item["status"] = status
        item["signal"].set()
        return {"id": approval_id, "status": status}


def tamamla(approval_id: str, *, status: str, elapsed_ms: int) -> None:
    if not isinstance(approval_id, str) or not _ID.fullmatch(approval_id):
        raise VeriOnayHatasi("Onay kimliği geçersiz.")
    if status not in {"completed", "failed", "cancelled"}:
        raise VeriOnayHatasi("Son durum geçersiz.")
    with _KILIT:
        item = _ONAYLAR.get(approval_id)
        if item is None or item["status"] != "approved":
            raise VeriOnayHatasi("Onaylı istek artık tamamlanabilir değil.")
        _audit("privacy.transmission.finished", item, status, elapsed_ms=elapsed_ms)
        item["status"] = status


def sifirla_test_icin() -> None:
    """Yalnız testlerde süreç içi kuyruğu temizle."""
    with _KILIT:
        for item in _ONAYLAR.values():
            if item["status"] == "pending":
                item["status"] = "cancelled"
                item["signal"].set()
        _ONAYLAR.clear()
