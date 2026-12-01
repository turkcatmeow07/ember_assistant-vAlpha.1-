# -*- coding: utf-8 -*-
"""LLM sistem istemini tek sorumlulukla, ayrılmış kaynaklardan oluşturur."""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parents[1]
PROMPT_DIR = APP_DIR / "prompts"

# Son kurulan istemin kişisel veri taşıyıp taşımadığı (veri politikası için). İş parçacığı başına tutulur;
# çağıran istemi kurmadan önce son_istemi_sifirla(), kurduktan hemen sonra son_istem_kisisel() çağırır.
_SON = threading.local()


def son_istemi_sifirla() -> None:
    _SON.kisisel = False


def son_istem_kisisel() -> bool:
    """Bu iş parçacığında en son kurulan istem kişisel veri (relevant/explicit profil belgesi) taşıyor mu?
    "always" belgeleri (ad, iletişim tercihi) kişisel sayılmaz. Sonuç son_istemi_sifirla() ile sıfırlanır."""
    return bool(getattr(_SON, "kisisel", False))


class PromptBuilder:
    """Persona, güvenlik, profil, davranış, kanal ve durum kaynaklarını birleştirir.

    Bu sınıf yetenek veya izin üretmez: yetenek kaydını okur; gerçek izinler araç
    kayıt/çalıştırma katmanında uygulanır.
    """

    def __init__(self, app_dir: Path | str | None = None) -> None:
        self.app_dir = Path(app_dir) if app_dir is not None else APP_DIR
        self.prompt_dir = self.app_dir / "prompts"

    @staticmethod
    def _read(path: Path, *, required: bool = False) -> str:
        try:
            value = path.read_text(encoding="utf-8-sig").strip()
        except OSError:
            if required:
                raise
            return ""
        return value

    def build(
        self,
        message: str | None = None,
        behavior_class: str | None = None,
        core_context: Any = None,
        *,
        channel: str = "text",
        tools_enabled: bool = False,
    ) -> str:
        ayrintili = os.environ.get("EMBER_PROMPT_VERBOSE") == "1"
        _SON.kisisel = False
        sections: list[str] = []
        identity_policy = self._read(self.prompt_dir / "kimlik_politikasi.txt", required=True)
        security = self._read(self.prompt_dir / "guvenlik_politikasi.txt", required=True)
        persona = "ana_metin.txt" if ayrintili else "runtime_core.txt"
        sections.extend((self._read(self.prompt_dir / persona, required=True), identity_policy, security))

        try:
            from kullanici.profil_yoneticisi import PROFIL_YONETICISI
            blok_fn = getattr(PROFIL_YONETICISI, "blok_ve_kisisel", None)
            if callable(blok_fn):
                profile, profile_kisisel = blok_fn(str(message or ""), max_chars=1600)
            else:   # tanınmayan yönetici: içerik bilinmiyor, fail-closed kişisel sayılır
                profile = PROFIL_YONETICISI.prompt_block(str(message or ""), max_chars=1600)
                profile_kisisel = True
            if profile:
                sections.append(profile)
                _SON.kisisel = bool(profile_kisisel)
        except Exception:  # noqa: BLE001 - profil sorunu sohbetin tamamını düşürmez
            pass

        if message is not None:
            try:
                from davranis import kisa_istem_eki, istem_eki
                sections.append((istem_eki if ayrintili else kisa_istem_eki)(message, behavior_class or "sohbet"))
            except (OSError, ValueError, KeyError):
                pass

        if str(channel or "text").casefold() in {"speech", "ses", "voice"}:
            voice_policy = self._read(self.prompt_dir / "kanallar" / "sesli.txt")
            if voice_policy:
                sections.append(voice_policy)

        try:
            from cekirdek.yetenek_kaydi import YETENEK_KAYDI
            sections.append(YETENEK_KAYDI.prompt_block(
                tools_for_turn=bool(tools_enabled), message=str(message or ""),
            ))
        except Exception as exc:  # noqa: BLE001 - denetim yoksa yeteneği var sayma
            sections.append(
                "GERÇEK YETENEK DURUMU: Denetim yapılamadı. Bir entegrasyonun çalıştığını varsayma; "
                f"mevcut araç şeması ve gerçek işlem sonucuyla doğrula. Denetim hatası: {type(exc).__name__}."
            )

        if core_context is None and message is not None:
            try:
                from cekirdek import CORE
                from davranis import davranis_profili
                profile = davranis_profili(message, behavior_class or "sohbet").sozluk()
                core_context = CORE.build_context(provider_class=behavior_class or "sohbet", behavior_profile=profile)
            except Exception:  # noqa: BLE001 - çekirdek bağlamı yoksa temel sohbet sürer
                core_context = None
        if core_context is not None:
            try:
                context_text = core_context.prompt_block()
                if context_text:
                    sections.append(context_text)
            except Exception:  # noqa: BLE001 - bozuk bağlam metin üretimini düşürmez
                pass

        from cekirdek.zaman import durum_metni
        sections.append(durum_metni())
        return "\n\n".join(section for section in sections if section)


DEFAULT_BUILDER = PromptBuilder()


def sistem_metni(message=None, behavior_class=None, core_context=None, *, channel="text", tools_enabled=False):
    """Geriden uyumlu fonksiyon arayüzü; gerçek iş PromptBuilder tarafından yapılır."""
    return DEFAULT_BUILDER.build(
        message=message,
        behavior_class=behavior_class,
        core_context=core_context,
        channel=channel,
        tools_enabled=tools_enabled,
    )
