# -*- coding: utf-8 -*-
"""Agent için yerel kullanıcı onaylı, geri alınabilir özel not ekleme aracı."""
from __future__ import annotations

import threading

from . import kayit


def _ekle(profile_id: str, text: str, *, iptal_olayi: threading.Event) -> str:
    """Append one private note only after approval; cancellation is checked before writing."""
    if not isinstance(iptal_olayi, threading.Event):
        raise ValueError("İptal sinyali geçersiz.")
    if iptal_olayi.is_set():
        raise RuntimeError("Not ekleme iptal edildi.")
    import agent_hafiza

    note = agent_hafiza.not_ekle(profile_id, text)
    return f"Not eklendi: {note['id']}. Kullanıcı bunu agent panelinden silebilir."


def kaydet() -> None:
    """Register the proposal-only tool; ordinary model tool execution remains blocked."""
    with kayit.KILIT:
        current = kayit.ARACLAR.get("agent_not_ekle")
        if (current is not None and current.kaynak == "agent-hafiza-onay"
                and current.risk == kayit.ONAY and current.onayli_islev is _ekle):
            return
    kayit.kaynak_temizle("agent-hafiza-onay")
    kayit.kaydet(kayit.Arac(
        ad="agent_not_ekle",
        aciklama=("Kullanıcının ayrı yerel onay vermesi halinde yalnız bu agent profiline özel bir not ekler. "
                  "Bu öneri mevcut görevden sonra kalıcı bilgi üretir; gizli/kişisel sır ekleme. "
                  "Kullanıcı daha sonra notu agent panelinden silebilir."),
        parametreler={"type": "object", "properties": {
            "profile_id": {"type": "string", "minLength": 1, "maxLength": 40},
            "text": {"type": "string", "minLength": 1, "maxLength": 1200},
        }, "required": ["profile_id", "text"]},
        islev=lambda **_kwargs: "Bu araç yalnızca yerel kullanıcı onayıyla çalışır.",
        risk=kayit.ONAY,
        kaynak="agent-hafiza-onay",
        onayli_islev=_ekle,
    ))
