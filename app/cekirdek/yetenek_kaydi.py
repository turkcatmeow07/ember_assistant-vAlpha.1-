# -*- coding: utf-8 -*-
"""EMBER'in gerçek yetenek durumunu manifest ve çalışma anı denetimleriyle üretir."""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any

APP_DIR = Path(__file__).resolve().parents[1]
MANIFEST_PATH = APP_DIR / "config" / "yetenekler.json"

_STATUS_TEXT = {
    "available": "KULLANILABİLİR",
    "available_not_started": "MEVCUT, HENÜZ BAŞLATILMADI",
    "configured_unverified": "YAPILANDIRILMIŞ, CANLI BAĞLANTI DOĞRULANMADI",
    "requires_setup": "KURULUM GEREKLİ",
    "disabled": "BİLEREK DEVRE DIŞI",
    "prototype_only": "YALNIZCA PROTOTİP",
    "not_implemented": "HENÜZ UYGULANMADI",
    "unsupported_platform": "BU İŞLETİM SİSTEMİNDE DESTEKLENMİYOR",
    "not_exposed_this_turn": "BU TURDA MODELE SUNULMADI",
    "unknown": "DURUM DOĞRULANAMADI",
}


class YetenekKaydi:
    """JSON manifestindeki yetenekleri bilinen ve izinli denetleyicilerle sorgular.

    Manifest yalnızca açıklama/katalog verisidir. Hiçbir manifest girdisi kendi başına
    modül import etmez, komut çalıştırmaz veya erişim yetkisi oluşturmaz.
    """

    def __init__(self, app_dir: Path | str | None = None, platform_name: str | None = None) -> None:
        self.app_dir = Path(app_dir) if app_dir is not None else APP_DIR
        self.manifest_path = self.app_dir / "config" / "yetenekler.json"
        self.platform_name = platform_name or os.name

    def _manifest(self) -> list[dict[str, Any]]:
        data = json.loads(self.manifest_path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("Desteklenmeyen yetenek manifest sürümü.")
        entries = data.get("capabilities")
        if not isinstance(entries, list):
            raise ValueError("Yetenek manifestinde capabilities listesi bulunmalı.")
        result = []
        seen = set()
        for item in entries:
            if not isinstance(item, dict):
                continue
            capability_id = item.get("id")
            detector = item.get("detector")
            if not isinstance(capability_id, str) or not capability_id or capability_id in seen:
                continue
            if detector not in {
                "llm_provider", "behavior_engine", "world_state", "telemetry", "notifications",
                "tasks", "reminder_storage", "not_implemented", "tools_for_turn", "mobile_pwa",
                "remote_access", "speech_output", "speech_input", "personal_notes", "disabled", "user_profile", "memory_pilot", "memory_graph",
            }:
                continue
            seen.add(capability_id)
            result.append(item)
        return result

    def _core(self):
        try:
            from cekirdek import CORE
            return CORE
        except Exception:  # noqa: BLE001 - tanılama sohbeti durdurmamalı
            return None

    def _check(self, detector: str, *, tools_for_turn: bool) -> tuple[str, str]:
        if detector == "not_implemented":
            return "not_implemented", "Kod tabanında bu entegrasyonun çalışan uygulaması bulunmuyor."
        if detector == "disabled":
            return "disabled", "Bu özellik mevcut ürün kararıyla kapalı."

        if detector == "llm_provider":
            try:
                import apiler
                return ("configured_unverified", "Etkin sağlayıcı ve erişim bilgisi mevcut; canlı ağ/API çağrısı bu denetimde yapılmadı.") if apiler.var_mi() else (
                    "requires_setup", "Etkin ve kullanılabilir bir LLM sağlayıcısı yapılandırılmalı."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Sağlayıcı durumu okunamadı ({type(exc).__name__})."

        if detector == "behavior_engine":
            required = self.app_dir / "davranis" / "motor.py"
            if not required.is_file():
                return "unknown", "Davranış motoru dosyası bulunamadı."
            try:
                from davranis import davranis_profili
                if callable(davranis_profili):
                    return "available", "Davranış motoru çalışma ortamında içe aktarılabiliyor."
                return "unknown", "Davranış motoru giriş noktası çağrılabilir değil."
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Davranış motoru yüklenemedi ({type(exc).__name__})."

        if detector == "world_state":
            required = ("world_state.py", "event_bus.py", "context.py", "runtime.py")
            if not all((self.app_dir / "cekirdek" / name).is_file() for name in required):
                return "unknown", "Çekirdek kaynaklarının bir bölümü eksik."
            core = self._core()
            needed = ("world_state", "event_bus", "context_builder", "build_context", "start_turn", "finish_turn")
            if core is None or not all(hasattr(core, name) for name in needed):
                return "unknown", "Ember Core çalışma nesnesi veya gerekli arayüzleri kullanılamıyor."
            return "available", "Ember Core nesnesi ve WorldState/EventBus/Context arayüzleri çalışma ortamında mevcut."

        if detector == "telemetry":
            if self.platform_name != "nt":
                return "unsupported_platform", "Windows sensör adaptörü yalnızca Windows üzerinde çalışır."
            core = self._core()
            if core is None:
                return "unknown", "Ember Core durumu okunamadı."
            try:
                running = bool(core.telemetry_status().get("service", {}).get("running"))
                return ("available", "Windows telemetri servisi çalışıyor.") if running else (
                    "available_not_started", "Telemetri uygulaması mevcut; servis şu anda çalışmıyor."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Telemetri durumu okunamadı ({type(exc).__name__})."

        if detector == "notifications":
            core = self._core()
            if core is None:
                return "unknown", "Ember Core durumu okunamadı."
            try:
                enabled = bool(core.notification_status().get("enabled"))
                return ("available", "Uygulama içi bildirim merkezi başlatılmış.") if enabled else (
                    "available_not_started", "Bildirim merkezi mevcut; henüz başlatılmamış."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Bildirim durumu okunamadı ({type(exc).__name__})."

        if detector == "tasks":
            try:
                from ember_depo import EmberDepo
                names = ("gorev_ekle", "gorevleri_listele", "gorev_durumunu_guncelle", "gorev_arsivle")
                ok = all(callable(getattr(EmberDepo, name, None)) for name in names)
                return ("available", "Görev kayıt API'si mevcut; veri SQLite deposuna yazılır.") if ok else (
                    "unknown", "Görev deposu API'si eksik."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Görev deposu denetlenemedi ({type(exc).__name__})."

        if detector == "reminder_storage":
            try:
                from ember_depo import EmberDepo
                names = ("hatirlatici_ekle", "hatirlaticilari_listele", "hatirlatici_ertele")
                ok = all(callable(getattr(EmberDepo, name, None)) for name in names)
                return ("available", "Hatırlatıcı kayıt/değiştirme API'si mevcut; zamanında otomatik teslim ayrı bir servis gerektirir.") if ok else (
                    "unknown", "Hatırlatıcı depo API'si eksik."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Hatırlatıcı deposu denetlenemedi ({type(exc).__name__})."

        if detector == "tools_for_turn":
            if tools_for_turn:
                return "available", "Bu tur için araç uygunluğu doğrulandı; kullanılabilir araç adları ayrıca araç bölümünde verilir."
            return "not_exposed_this_turn", "Bu tur için araç şeması modele sunulmuyor."

        if detector == "mobile_pwa":
            required = ("arayuz.html", "gorevler.html", "panel.html", "manifest.webmanifest", "service-worker.js")
            ok = all((self.app_dir / "web" / name).is_file() for name in required)
            return ("available", "Mobil PWA kaynakları mevcut; telefondan erişim için uzak erişim ayrıca kurulmalıdır.") if ok else (
                "unknown", "Mobil istemci dosyalarının bir bölümü eksik."
            )

        if detector == "remote_access":
            try:
                import remote_access
                cfg = remote_access.load_config(self.app_dir / "data" / "remote_access.json")
                configured = bool(cfg.get("enabled") and cfg.get("allowed_logins") and cfg.get("origin"))
                return ("configured_unverified", "Tailscale Serve izin kaydı mevcut; canlı uçtan uca bağlantı bu kontrolde doğrulanmadı.") if configured else (
                    "requires_setup", "Tailscale Serve kimliği/origin ayarı bu kurulumda tamamlanmamış."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Uzak erişim yapılandırması okunamadı ({type(exc).__name__})."

        if detector == "speech_output":
            if not (self.app_dir / "ember_sesli.py").is_file():
                return "unknown", "Sesli yanıt modülü bulunamadı."
            needed = ("numpy", "sounddevice", "ema_lightning")
            missing = [name for name in needed if importlib.util.find_spec(name) is None]
            if missing:
                return "requires_setup", "Yerel ses bağımlılıkları eksik: " + ", ".join(missing) + "."
            return "available_not_started", "Yerel TTS kodu ve bağımlılıkları mevcut; ses aygıtı ve motorun çalışma durumu ayrıca kontrol edilmelidir."

        if detector == "speech_input":
            if self.platform_name != "nt":
                return "unsupported_platform", "Mikrofonla uyandırma yalnızca Windows masaüstü oturumunda çalışır."
            if not (self.app_dir / "ember_uyanici.py").is_file():
                return "unknown", "Uyandırıcı modülü bulunamadı."
            missing = [name for name in ("numpy", "sounddevice", "vosk") if importlib.util.find_spec(name) is None]
            model = (self.app_dir / "vosk_model").is_dir() or any(self.app_dir.glob("vosk-model*"))
            if missing or not model:
                eksik = missing + ([] if model else ["Türkçe Vosk modeli"])
                return "requires_setup", "Uyandırma kurulumu eksik: " + ", ".join(eksik) + " (KUR.bat)."
            try:
                import time as _time
                durum = json.loads((self.app_dir / "data" / "uyanici_durum.json").read_text(encoding="utf-8"))
                taze = _time.time() - float(durum.get("t", 0)) < 5
            except (OSError, ValueError, TypeError):
                durum, taze = {}, False
            if not taze:
                return "available_not_started", "Uyandırıcı kurulu; dinleyici süreci şu anda çalışmıyor."
            mod = durum.get("mod", "kapali")
            if mod in ("dinliyor", "komut"):
                return "available", "Mikrofon akışı açık; 'Ember' / 'Hey Ember' uyandırma sözü bekleniyor (yerel, çevrimdışı)."
            if mod == "hata":
                return "requires_setup", "Mikrofon açılamadı: " + str(durum.get("ayrinti", ""))[:160]
            return "available_not_started", "Dinleyici çalışıyor ama mikrofon kapalı."

        if detector == "personal_notes":
            try:
                from kisisel_hafiza import hafiza_dizini, HafizaHatasi
                dizin = hafiza_dizini()
            except Exception as exc:  # noqa: BLE001 - HafizaHatasi dahil; tanılama sohbeti durdurmamalı
                return "requires_setup", "Hafıza konumu geçersiz: " + str(exc)[:160]
            return "available", f"Notlar proje dışındaki klasörde tutulur: {dizin}"

        if detector == "user_profile":
            required = (self.app_dir / "kullanici" / "profil_yoneticisi.py", self.app_dir / "kullanici" / "profil_index.json")
            if not all(path.is_file() for path in required):
                return "unknown", "Kullanıcı profili yöneticisi veya manifesti eksik."
            try:
                from kullanici.profil_yoneticisi import ProfilYoneticisi
                manager = ProfilYoneticisi(
                    self.app_dir / "kullanici" / "profil_index.json",
                    self.app_dir / "kullanici" / "profil",
                )
                health = manager.health()
                if health["ok"]:
                    return "available", f"Kullanıcı profilindeki {health['document_count']} özel belge doğrulandı."
                return "requires_setup", "Profil belgeleri eksik veya hatalı: " + ", ".join(health.get("missing", []))
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Profil durumu okunamadı ({type(exc).__name__})."

        if detector == "memory_pilot":
            pilot = (self.app_dir / "hafiza_pilot" / "cognee_turkce_pilot.py").is_file()
            return ("prototype_only", "Cognee ayrı pilot olarak mevcut; üretim sohbetine bağlı genel amaçlı kalıcı hafıza yok.") if pilot else (
                "not_implemented", "Üretim uzun süreli hafıza sistemi yok."
            )

        if detector == "memory_graph":
            try:
                import kisisel_hafiza
                import araclar.hafiza
                ready = callable(getattr(kisisel_hafiza, "graf_ara", None)) and callable(getattr(araclar.hafiza, "kaydet", None))
                return ("available", "Açıkça kaydedilmiş notlar ilişki grafiğinde aranabilir; yalnızca ilgili turda salt-okunur araçla açılır.") if ready else (
                    "unknown", "Hafıza arama modülü veya araç kaydı eksik."
                )
            except Exception as exc:  # noqa: BLE001
                return "unknown", f"Hafıza grafiği denetlenemedi ({type(exc).__name__})."

        return "unknown", "Tanımlanmamış yetenek denetleyicisi."

    def snapshot(self, *, tools_for_turn: bool = False, include_ids: set[str] | None = None) -> dict[str, Any]:
        generated = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        capabilities = []
        for item in self._manifest():
            if include_ids is not None and item.get("id") not in include_ids:
                continue
            status, evidence = self._check(item["detector"], tools_for_turn=tools_for_turn)
            capabilities.append({
                "id": item["id"],
                "name": item.get("name", item["id"]),
                "description": item.get("description", ""),
                "status": status,
                "status_label": _STATUS_TEXT.get(status, _STATUS_TEXT["unknown"]),
                "evidence": evidence,
                "scope": item.get("scope", []),
                "source": item.get("source", []),
            })
        return {"schema_version": 1, "generated_at": generated, "capabilities": capabilities}

    @staticmethod
    def _prompt_ids(message: str) -> set[str]:
        text = str(message or "").casefold().replace("ı", "i").replace("İ", "i")
        if any(term in text for term in ("neler yapabil", "hangi özellik", "hangi yetenek", "neler mevcut", "tüm yetenek", "sistem durumu")):
            return set()
        ids = {"llm.text_chat", "behavior.modes", "tools.current_turn", "memory.profile", "memory.notes", "memory.long_term"}
        groups = {
            "system.telemetry": ("cpu", "ram", "bellek kullanimi", "disk", "pil", "bilgisayar durumu", "donanim"),
            "notifications.in_app": ("bildirim", "uyari listesi"),
            "tasks.storage": ("gorev", "yapilacak", "planim", "bugun ne yap"),
            "reminders.storage": ("hatirlatici", "hatirlatma"),
            "reminders.delivery": ("kendiliginden bildir", "zamaninda uyar"),
            "mobile.pwa": ("telefon", "pwa", "mobil uygulama"),
            "mobile.remote_access": ("tailscale", "uzaktan erisim", "telefon baglantisi"),
            "speech.output": ("sesli yanit", "tts", "elevenlabs", "ses saglayici"),
            "speech.input": ("mikrofon", "vosk", "konusma tanima", "stt"),
            "integrations.calendar": ("takvim", "google calendar"),
            "integrations.email": ("e-posta", "email", "gmail"),
            "integrations.spotify": ("spotify",),
            "desktop.control": ("fareyi", "klavyeyi", "bilgisayari kontrol"),
        }
        for capability, terms in groups.items():
            if any(term in text for term in terms):
                ids.add(capability)
        return ids

    def prompt_block(self, *, tools_for_turn: bool = False, max_chars: int = 1300,
                     message: str | None = None) -> str:
        include_ids = None if message is None else self._prompt_ids(message)
        if include_ids == set():
            max_chars = max(max_chars, 2400)
        snapshot = self.snapshot(tools_for_turn=tools_for_turn, include_ids=include_ids)
        lines = [
            "GERÇEK YETENEK DURUMU — ÇALIŞMA ANINDA DENETLENDİ",
            "Bu liste mevcut uygulama kodu, yapılandırması ve bu turdaki araç uygunluğundan üretilmiştir. "
            "Bir yeteneğin manifestte yazması tek başına kullanılabilir olduğu anlamına gelmez.",
        ]
        for item in snapshot["capabilities"]:
            line = f"- [{item['status_label']}] {item['name']}: {item['evidence']}"
            if sum(len(x) + 1 for x in lines) + len(line) > max_chars:
                break
            lines.append(line)
        lines.append(
            "YETENEK KURALI: Yalnızca KULLANILABİLİR durumundaki yeteneği o anda kullanılabilir say. "
            "'Mevcut, henüz başlatılmadı' durumunda servisin çalıştığını söyleme; "
            "'yapılandırılmış, canlı bağlantı doğrulanmadı' durumunu bağlı/çalışıyor diye sunma. "
            "Prototip, devre dışı veya uygulanmamış özellikleri varmış gibi gösterme. "
            "Gerçek işlem sonucunu ayrıca doğrula."
        )
        return "\n".join(lines)


YETENEK_KAYDI = YetenekKaydi()
