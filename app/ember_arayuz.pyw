# -*- coding: utf-8 -*-
"""
EMBER arayüzü. Çift tıkla: sunucu kalkar, pencere açılır, pencere kapanınca her şey kapanır.

Uygulama kaynakları app/ altında, istem metni prompts/ ve HTML sayfaları web/ altındadır.
Sohbet metni ember.py'nin istemiyle, ses ember_sesli.py'nin EMA hattıyla çalışır; ikisine de dokunmaz.
Ses yüklenirken ya da yüklenemezse sohbet yazıyla devam eder.
Günlük: data/arayuz.log
"""
import atexit
import base64
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import sqlite3
import threading
import time
import traceback
import urllib.error
import urllib.request
import webbrowser
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
os.chdir(KLASOR)
sys.path.insert(0, str(KLASOR))
VERI = KLASOR / "data"
VERI.mkdir(exist_ok=True)

# .pyw'de konsol yok; print ve hata çıktıları günlüğe gitsin
_gunluk = VERI / "arayuz.log"
try:
    if _gunluk.exists() and _gunluk.stat().st_size > 1_000_000:
        _gunluk.unlink()
    _f = open(_gunluk, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _f
except Exception:
    pass

import apiler  # noqa: E402
import ses_apis  # noqa: E402
import combo  # noqa: E402
import ember  # noqa: E402
import router  # noqa: E402
import kisisel_hafiza  # noqa: E402
import telefon_ses  # noqa: E402
import ses_router  # noqa: E402
import ses_kayit  # noqa: E402
import telefon_eylem  # noqa: E402
import remote_access  # noqa: E402
import agent_profilleri  # noqa: E402
import agent_calistir  # noqa: E402
import agent_etkinlik  # noqa: E402
import agent_izin  # noqa: E402
import agent_onay  # noqa: E402
import veri_onay  # noqa: E402
import kota_defteri  # noqa: E402
import agent_hafiza  # noqa: E402
from cekirdek import CORE  # noqa: E402

try:                # araç katmanı (internet, beceri, MCP) isteğe bağlıdır
    import araclar  # noqa: E402
except Exception:   # noqa: BLE001
    araclar = None
from ember_depo import EmberDepo, DepoHatasi  # noqa: E402

# Görev verileri yalnızca bu bilgisayardaki SQLite dosyasında tutulur.
depo = EmberDepo(VERI / "ember_asistan.db")

PORT = 8765
ADRES = f"http://127.0.0.1:{PORT}"
BOLUCU = re.compile(r"(?<=[.!?…])\s+|\n+")

D = {
    "ses": "devre_disi",   # devre_disi | yukleniyor | hazir | hata
    "ses_hata": "",
    "ses_acik": False,
    "aktif": False,
    "nesil": 0,
    "gecmis_kisisel": False,   # geçmişteki bir tur kişisel veri kullandı: geçmiş yalnız izinli sağlayıcıya gider
    "son_nabiz": 0.0,
    "nabiz_goruldu": False,
    "kapanis": None,
    "uyan": {"n": 0, "komut": "", "t": 0.0},   # dış uyandırıcıdan gelen sinyal
    "canli": 0.0,      # pencere yokken gelen uyandırma: sunucu, pencere açılsın diye bir süre daha yaşar
    "arka_plan": "--arka-plan" in sys.argv,
    "uzak": False,
    "basla": time.time(),
}
gecmis = []
kilit = threading.Lock()      # aynı anda tek cevap
dur = threading.Event()       # çalışan cevabı kes
seviye = {"v": 0.0, "t": 0.0}
es = None                     # ember_sesli modülü, ses hazır olunca dolar
ses_yukleme_kilidi = threading.Lock()  # aynı anda iki EMA motoru başlatılmasın
duzelt = None                 # ingilizce_duzelt
bol = None                    # virgulde_bol


def gunluge(*a):
    print(time.strftime("%H:%M:%S"), *a)


def _telemetri_sayisi(deger, *, en_az=0.0, en_cok=None):
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        return None
    try:
        sayi = float(deger)
    except (OverflowError, TypeError, ValueError):
        return None
    if not math.isfinite(sayi):
        return None
    if sayi < en_az or (en_cok is not None and sayi > en_cok):
        return None
    return round(sayi, 2)


def _yerel_telemetri_gorunumu():
    """Yerel tanı API'si için yalnız ölçüm alanlarını sır ve içerik olmadan hazırla."""
    telemetry = CORE.telemetry_status()
    service = telemetry.get("service") if isinstance(telemetry, dict) else None
    service = service if isinstance(service, dict) else {}
    metrics = service.get("latest_metrics")
    metrics = metrics if isinstance(metrics, dict) else {}
    memory = metrics.get("memory") if isinstance(metrics.get("memory"), dict) else {}
    process_memory = metrics.get("process_memory") if isinstance(metrics.get("process_memory"), dict) else {}

    service_status = service.get("status")
    if not isinstance(service_status, str) or service_status not in {"starting", "running", "stopped", "unsupported", "error"}:
        service_status = "unknown"
    interval = service.get("interval_seconds")
    if isinstance(interval, bool) or not isinstance(interval, int) or not 10 <= interval <= 600:
        interval = None
    sample_count = service.get("sample_count")
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 0:
        sample_count = 0

    capacity = CORE.resource_capacity_status()
    capacity = capacity if isinstance(capacity, dict) else {}
    capacity_status = capacity.get("status")
    if not isinstance(capacity_status, str) or capacity_status not in {"normal", "constrained", "unknown"}:
        capacity_status = "unknown"
    capacity_reason = capacity.get("reason")
    if not isinstance(capacity_reason, str) or capacity_reason not in {
        "trusted_local_measurement_unavailable", "cpu_pressure", "memory_pressure",
        "within_measured_budget",
    }:
        capacity_reason = "unknown"

    return {
        "status": service_status,
        "running": service.get("running") is True,
        "supported": service.get("supported") is True,
        "interval_seconds": interval,
        "last_sample_at": service.get("last_sample_at") if isinstance(service.get("last_sample_at"), str) else None,
        "sample_count": min(sample_count, 1_000_000_000),
        "metrics": {
            "cpu_percent": _telemetri_sayisi(metrics.get("cpu_percent"), en_cok=100.0),
            "memory_percent": _telemetri_sayisi(memory.get("percent"), en_cok=100.0),
            "memory_available_gb": _telemetri_sayisi(memory.get("available_gb")),
            "process_memory": {
                "working_set_mb": _telemetri_sayisi(process_memory.get("working_set_mb")),
                "private_mb": _telemetri_sayisi(process_memory.get("private_mb")),
            },
        },
        "resource_capacity": {
            "status": capacity_status,
            "max_parallel_subagents": 2 if capacity.get("max_parallel_subagents") == 2 else 1,
            "reason": capacity_reason,
        },
    }


def konusuyor_mu(pay=0.8):
    """EMBER şu an (ya da hemen önce) ses çalıyor mu? Kendi sesini duyup tetiklenmemek için pay bırakılır."""
    return bool(es is not None and (time.time() - seviye["t"] < pay or es.ses_q.qsize() > 0))


def pencere_one_getir():
    """Açık EMBER penceresini öne getirir (yalnızca Windows, elinden geleni yapar). Başlığı 'EMBER' olan pencereyi
    bulur. Windows başka uygulamanın öne çıkmasını bazen engeller; o durumda görev çubuğunda yanıp söner."""
    if os.name != "nt":
        return
    try:
        import ctypes
        u = ctypes.windll.user32
        bulunan = []
        TUR = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def bak(h, _):
            if u.IsWindowVisible(h):
                tampon = ctypes.create_unicode_buffer(256)
                u.GetWindowTextW(h, tampon, 256)
                if tampon.value.strip().upper() == "EMBER" or tampon.value.strip().upper().startswith("EMBER -"):
                    bulunan.append(h)
            return True

        u.EnumWindows(TUR(bak), 0)
        for h in bulunan[:1]:
            if u.IsIconic(h):
                u.ShowWindow(h, 9)          # SW_RESTORE
            u.keybd_event(0x12, 0, 0, 0)    # Alt'a basılmış gibi yap: öne alma kısıtını gevşetir
            u.SetForegroundWindow(h)
            u.keybd_event(0x12, 0, 2, 0)
    except Exception:
        gunluge("pencere öne getirilemedi:\n" + traceback.format_exc())


# ---------------------------------------------------------------------------
# Ses: ember_sesli.py'deki EMA hattını olduğu gibi kullanır; yalnızca çalıcıyı,
# halkanın sesle nefes alabilmesi için ses seviyesini de ölçen sürümle değiştirir.
# ---------------------------------------------------------------------------
def ses_baslat():
    global es, duzelt, bol
    if not ses_yukleme_kilidi.acquire(blocking=False):
        return
    D["ses"] = "yukleniyor"
    D["ses_hata"] = ""
    try:
        import numpy as np
        import ember_sesli as m
        from ingilizce_norm import ingilizce_duzelt, virgulde_bol

        def calici(akim):
            while True:
                parca = m.ses_q.get()
                if parca is None:
                    seviye["v"] = 0.0
                    m.bitti.set()
                    continue
                if m.iptal.is_set():
                    continue
                if m.ilk_ses[0] is None:
                    m.ilk_ses[0] = time.time()
                veri = np.asarray(parca, dtype="float32").reshape(-1, 1)
                for i in range(0, len(veri), 2400):
                    if m.iptal.is_set():
                        break
                    blok = veri[i:i + 2400]
                    seviye["v"] = float(np.sqrt(np.mean(blok * blok)))
                    seviye["t"] = time.time()
                    akim.write(blok)

        m.calici = calici       # sesi_yukle bu adı çalışma anında çözer
        m.sesi_yukle()
        duzelt = ingilizce_duzelt
        bol = virgulde_bol
        es = m
        D["ses"] = "hazir"
        gunluge("ses hazır")
    except Exception as e:
        es = None
        D["ses"] = "hata"
        D["ses_hata"] = f"{type(e).__name__}: {e}"
        gunluge("ses yüklenemedi:\n" + traceback.format_exc())
    finally:
        ses_yukleme_kilidi.release()


# ---------------------------------------------------------------------------
# Model akışı (ember_sesli.llm_akis ile aynı istek; hata kodunu da taşır)
# ---------------------------------------------------------------------------
class LLMHata(Exception):
    def __init__(self, kod, ayrinti=""):
        super().__init__(f"HTTP {kod} {ayrinti}".strip() if kod else ayrinti)
        self.kod = kod


def limit_bekleme(h, govde):
    """429'da beklenecek saniye: Retry-After başlığı, yoksa mesajdaki 'try again in 6.0675s'."""
    try:
        return float(h.headers.get("retry-after"))
    except (TypeError, ValueError):
        pass
    m = re.search(r"try again in\s*(?:(\d+)m)?\s*([\d.]+)\s*(ms|s)\b", govde)
    if not m:
        return None
    sn = float(m.group(2)) / (1000 if m.group(3) == "ms" else 1)
    return sn + 60 * int(m.group(1) or 0)


def ses_yenilemeyi_baslat():
    """Arayüzden istenen EMA yeniden yüklemesini arka planda başlatır.
    Önceki yükleme kilidini bırakana dek bekler; hızlı tıklamada kilitli durum takılı kalmaz.
    """
    def bekle_ve_baslat():
        while ses_yukleme_kilidi.locked():
            time.sleep(0.05)
        ses_baslat()
    threading.Thread(target=bekle_ve_baslat, daemon=True).start()


def llm_akis(mesaj, onceki, kanal="text", onay_yaz=None):
    """Sağlayıcı yedeği, limitte soğutma ve kural denetimi router.py'de."""
    # Ngrok üzerinden gelen istekte araçlar, data/araclar.json'da "uzaktan": true yazmadıkça kapalıdır.
    arac = False if (D.get("uzak") and not (araclar and araclar.uzaktan_izinli())) else None
    # Geçmiş kişisel veriden türemiş cevaplar taşıyorsa sonraki turlar da kişisel sayılır (sıfırlamaya kadar).
    veri = {"kisisel": True} if (D.get("gecmis_kisisel") and onceki) else {}
    onay = {}
    if callable(onay_yaz) and not D.get("uzak"):
        onay = {
            "veri_onayla": lambda gorunum, iptal: veri_onay.istek_ve_bekle(
                provider=gorunum["provider"], model=gorunum["model"], endpoint=gorunum["endpoint"],
                body=gorunum["body"], data_kind=gorunum["data_kind"],
                cost_class=gorunum.get("cost_class", "unknown"),
                cancel_event=iptal, notify=onay_yaz,
            ),
            "veri_onay_sonuc": lambda onay_id, status, elapsed_ms: veri_onay.tamamla(
                onay_id, status=status, elapsed_ms=elapsed_ms,
            ),
        }
    try:
        yield from router.akis_denetimli(mesaj, onceki, dur=dur, arac=arac, kanal=kanal,
                                         **veri, **onay)
    except router.RouterHatasi as h:
        raise LLMHata(h.kod, h.ayrinti)
    finally:
        if router.SON.get("model"):
            gunluge("model:", router.SON.get("saglayici"), router.SON.get("model"),
                    router.SON.get("sinif"), router.SON.get("denetim") or "")


# ---------------------------------------------------------------------------
# Bir cevap: yazıyı akıtır, cümle cümle seslendirir. yaz(olay) tarayıcıya olay yollar.
# ---------------------------------------------------------------------------
def _tts_rotasi():
    etkin = bool(ses_apis.tum().get("enabled"))
    return etkin, ses_router.tts_provider()


def _ema_tts_rotada(etkin, rota):
    return not etkin or any(x.get("kind") == "ema" for x in rota)


def cevapla(mesaj, yaz, agent_profile_id=None):
    t0 = time.time()
    nesil = D["nesil"]
    tam, tampon = "", ""
    ilk_metin = None
    k = {"kod": False, "gonderildi": False}
    etkin, tts_rotasi = _tts_rotasi()
    uzak_tts = bool(etkin and D["ses_acik"] and tts_rotasi
                    and tts_rotasi[0].get("kind") == "elevenlabs")
    ema_rotada = _ema_tts_rotada(etkin, tts_rotasi)
    m = es if (D["ses"] == "hazir" and D["ses_acik"] and not D.get("uzak") and ema_rotada) else None
    if m:
        m.ilk_ses[0] = None
        m.iptal.clear()
        m.bitti.clear()
    kesildi, hata = False, None
    tur_kisisel, llm_yolu = False, False   # bu turun cevabı kişisel veriden türetildi mi? / model yolu mı kullanıldı?

    def gonder(parca):
        parca = parca.strip()
        if not parca or not D["ses_acik"] or (m is None and not uzak_tts):
            return
        n = parca.count("```")
        if n:
            if n % 2 == 1:
                k["kod"] = not k["kod"]
            return
        if k["kod"]:
            return
        k["gonderildi"] = True
        if uzak_tts:
            for provider in tts_rotasi:
                if provider.get("kind") == "elevenlabs":
                    try:
                        ses = ses_router.synthesize_elevenlabs(provider, duzelt(parca))
                        yaz({"o": "audio", "mime": "audio/mpeg", "data": base64.b64encode(ses).decode("ascii")})
                        return
                    except Exception as exc:
                        gunluge("ses TTS sağlayıcı hatası", provider.get("id"), type(exc).__name__)
                elif provider.get("kind") == "ema" and m is not None:
                    m.metin_q.put(duzelt(parca))
                    return
            return
        m.metin_q.put(duzelt(parca))

    def sesi_bekle():
        if m is None:
            return
        m.metin_q.put(None)
        bitis = time.time() + 180
        while not m.bitti.wait(0.1):
            if dur.is_set() and not m.iptal.is_set():
                m.iptal.set()
            if time.time() > bitis:
                m.iptal.set()
                break
        m.bitti.clear()
        m.iptal.clear()

    yaz({"o": "basla", "ses": m is not None or uzak_tts})
    try:
        if agent_profile_id:
            # Profil seçimi açıkça görev çalıştırıcısına gider; doğal dildeki hafıza/eylem
            # kısayollarını atlar ve agent_calistir yetki sınırlarını korur.
            sonuc = agent_calistir.calistir(agent_profile_id, mesaj, cancel_event=dur)
            akis = iter([sonuc["result"]])
            tur_kisisel = bool(sonuc.get("personal_data"))
            gunluge("sohbet agent tamamlandı", sonuc["profile_id"], sonuc["profile_name"],
                    sonuc["provider"], sonuc["model"], sonuc["elapsed_ms"], "ms")
        else:
            # "not al: ..." gibi açık hafıza komutları modele gitmeden, doğrudan çalışır (modelin hafızaya yazması yok).
            yerel = kisisel_hafiza.komut_isle(mesaj, kaynak="telefon" if D.get("uzak") else "pc")
            if yerel is not None:
                tur_kisisel = True      # not içeriği/numaraları geçmişe girer; sonraki turlarda sağlayıcıya giderdi
            if yerel is None:
                tel = telefon_eylem.komut_isle(mesaj, bool(D.get("uzak")))
                if tel is not None:
                    yerel = tel[0]
                    if tel[1] and telefon_eylem.eylem_gecerli_mi(tel[1].get("url")):
                        yaz({"o": "eylem", "ad": str(tel[1]["ad"])[:60], "url": tel[1]["url"]})
            akis = iter([yerel]) if yerel is not None else llm_akis(
                mesaj, list(gecmis), kanal="speech" if m is not None else "text",
                onay_yaz=yaz if not D.get("uzak") else None,
            )
            llm_yolu = yerel is None
        for d in akis:
            if dur.is_set():
                kesildi = True
                break
            if ilk_metin is None:
                ilk_metin = time.time() - t0
            tam += d
            tampon += d
            yaz({"o": "tok", "d": d})
            parcalar = BOLUCU.split(tampon)
            tampon = parcalar[-1]
            for p in parcalar[:-1]:
                gonder(p)
            if m and not k["gonderildi"]:
                b = bol(tampon)
                if b:
                    gonder(b[0])
                    tampon = b[1]
        if dur.is_set():
            kesildi = True
        if llm_yolu:
            try:
                akis.close()    # iptalde bile router'ın finally'si çalışsın; kişisel veri izi SON'a yazılsın
            except Exception:
                pass
            tur_kisisel = bool(router.SON.get("kisisel_veri"))
        if not kesildi:
            gonder(tampon)
            if not tam.strip():
                hata = LLMHata(0, "boş cevap geldi (düşünme token'ı dolmuş olabilir)")
    except Exception as e:
        hata = e
        kesildi = bool(dur.is_set())
        gunluge("model hatası:\n" + traceback.format_exc())

    yaz({"o": "yazildi"})

    if hata is not None and not kesildi:
        sesi_bekle()
        kod = getattr(hata, "kod", 0)
        gunluge("model hatası (ham):", str(hata)[:400])
        cumle = (ember.VERI_POLITIKASI_CUMLESI if "veri politikası" in str(hata)
                 else ember.hata_cumlesi_sec(kod, ember.hata_bekleme(str(hata))))
        yaz({"o": "hata", "d": cumle, "teknik": ember.teknik_ozet(str(hata), kod), "kod": kod})
        if m and D["ses_acik"] and not dur.is_set():
            m.metin_q.put(duzelt(cumle))
            sesi_bekle()
        return tam, ilk_metin, None, False, True

    sesi_bekle()
    if tam.strip() and nesil == D["nesil"]:
        gecmis.append({"role": "user", "content": mesaj})
        gecmis.append({"role": "assistant", "content": tam})
        gecmis[:] = gecmis[-ember.EN_FAZLA_GECMIS:]
        if tur_kisisel:
            D["gecmis_kisisel"] = True
    ilk_ses = (m.ilk_ses[0] - t0) if (m and m.ilk_ses[0]) else None
    yaz({"o": "bitti", "ilk_metin": ilk_metin, "ilk_ses": ilk_ses, "kesildi": kesildi})
    return tam, ilk_metin, ilk_ses, kesildi, False


# ---------------------------------------------------------------------------
# API listesi (arayüze giden görünüm; anahtarın tamamı hiçbir zaman gönderilmez)
# ---------------------------------------------------------------------------
def api_gorunum():
    simdi = time.time()
    cikti = []
    for e in apiler.tum():
        d = router.DURUM.get(e["id"])
        cikti.append({
            "id": e["id"], "ad": e["ad"], "adres": e["adres"], "model": e["model"],
            "aktif": e.get("aktif", True), "kapsam": e.get("kapsam", "hepsi"),
            "veri_sinifi": apiler.veri_politikasi.sinif_oku(e),
            "kisisel_veri_modu": apiler.veri_politikasi.etkin_mod(e) if e.get("kisisel_veri_modu") is not None else None,
            "anahtar": apiler.maske(e.get("anahtar", "")),
            "soguma": max(0, int(router.SOGUMA.get(e["id"], 0) - simdi)),
            "son": {"tamam": d["tamam"], "kod": d["kod"], "ayrinti": d["ayrinti"]} if d else None,
            "kota": kota_defteri.gorunum(e["id"]),
        })
    return cikti


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
class H(BaseHTTPRequestHandler):
    server_version = "ember"

    def log_message(self, *a):
        pass

    def end_headers(self):
        # Web arayüzünü çerçeveleme ve istemci tarafı cihaz izinlerini varsayılan olarak kapat.
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        # Mikrofon yalnızca telefon (Tailscale) oturumunda, bas-konuş için açılır; yerel pencerede kapalı kalır.
        mik = "(self)" if self._uzak_istegi() else "()"
        self.send_header("Permissions-Policy", f"microphone={mik}, camera=(), geolocation=()")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("X-Permitted-Cross-Domain-Policies", "none")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' blob:; "
            "font-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        if self._tailscale_baslik_var():
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        super().end_headers()

    def _tailscale_baslik_var(self):
        return remote_access.has_tailscale_identity(self.headers)

    def _tailscale_istegi(self):
        return self._tailscale_baslik_var()

    def _uzak_istegi(self):
        return self._tailscale_istegi() or self._ngrok_istegi()

    def _tailscale_kimligi_tamam(self):
        return remote_access.tailscale_request_allowed(
            self.headers, self.command, self.headers.get("Host")
        )

    def _ngrok_istegi(self):
        return bool(self.headers.get("X-Forwarded-Host"))

    def _kaynak_get_tamam(self):
        """GET kaynağını yerel Origin veya doğrulanmış Tailscale Serve kimliğiyle sınırla."""
        if self._tailscale_istegi():
            return self._tailscale_kimligi_tamam()
        # Eski ngrok tüneli kapatıldı. X-Forwarded-* başlıkları istemci tarafından
        # taklit edilebildiğinden uzak kimlik doğrulaması olarak hiçbir zaman kullanılmaz.
        if self._ngrok_istegi():
            return False
        origin = (self.headers.get("Origin") or "").strip().rstrip("/")
        return not origin or origin in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}")

    def _kaynak_tamam(self):
        """POST CSRF koruması: Tailscale kimliği + sabit HTTPS Origin veya yerel Origin."""
        if self._tailscale_istegi():
            return self._tailscale_kimligi_tamam()
        if self._ngrok_istegi():
            return False
        origin = (self.headers.get("Origin") or "").strip().rstrip("/")
        # Yerel masaüstü için Origin yokluğu kabul edilir; sunucu loopback'e bind edilir.
        return not origin or origin in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}")

    def _host_tamam(self):
        host = self.headers.get("Host", "")
        if remote_access.local_host_allowed(host):
            return True
        # Tailscale Serve bazı sürümlerde Host'u tailnet adı, bazılarında upstream
        # localhost olarak iletebilir. Yalnızca doğrulanmış Serve kimliğiyle ts.net kabul edilir.
        config = remote_access.load_config()
        expected_origin = config.get("origin")
        if self._tailscale_istegi() and remote_access.is_tailscale_host(host):
            return (not expected_origin) or remote_access.valid_tailscale_origin(
                expected_origin, host, expected_origin
            )
        return False

    def _uzak_yonetim_engeli(self, yol, yontem):
        """Telefon istemcisi sohbet/görev kullanır; sağlayıcı ve sistem yönetimi yereldir."""
        if not self._uzak_istegi():
            return False
        if yontem == "GET" and yol in {"/panel", "/apiler", "/combolar", "/gunluk", "/araclar", "/ses-apiler", "/ses-kayitlari", "/agent-profilleri", "/agent-hafiza", "/agent-etkinlikleri", "/agent-yetki-durumu", "/agent-onaylar"}:
            return True
        if yontem == "POST":
            if yol.startswith(("/apiler/", "/combolar/", "/ses-apiler/", "/ses-kayitlari/", "/agent-profilleri/", "/agent-hafiza/", "/agent-onaylar/", "/veri-onaylar/")):
                return True
            if yol in {"/araclar/yenile", "/ses", "/ses/yenile", "/uyan", "/mikrofon"}:
                return True
        return False

    def _json(self, nesne, kod=200):
        veri = json.dumps(nesne, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(veri)

    def _bildirim_merkezini_hazirla(self):
        if not CORE.notification_status().get("enabled"):
            CORE.start_notifications(db_path=VERI / "ember_core.db")

    def do_GET(self):
        if not self._host_tamam():
            return self._json({"hata": "host"}, 403)
        if not self._kaynak_get_tamam():
            return self._json({"hata": "kaynak doğrulanamadı"}, 403)
        yol = self.path.split("?")[0]
        if self._uzak_yonetim_engeli(yol, "GET"):
            return self._json({"hata": "Bu yönetim bölümü yalnızca bilgisayardan kullanılabilir."}, 403)
        if yol == "/manifest.webmanifest":
            veri = (KLASOR / "web" / "manifest.webmanifest").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(veri)
        elif yol == "/ember-icon.svg":
            veri = (KLASOR / "web" / "ember-icon.svg").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(veri)
        elif yol in {"/ember-icon-180.png", "/ember-icon-192.png", "/ember-icon-512.png"}:
            veri = (KLASOR / "web" / yol.lstrip("/")).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(veri)
        elif yol == "/service-worker.js":
            veri = (KLASOR / "web" / "service-worker.js").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Service-Worker-Allowed", "/")
            self.end_headers()
            self.wfile.write(veri)
        elif yol in ("/", "/panel"):
            try:
                WEB = KLASOR / "web"
                veri = (WEB / ("panel.html" if yol == "/panel" else "arayuz.html")).read_bytes()
            except OSError:
                return self._json({"hata": "arayuz.html ya da panel.html bulunamadı"}, 500)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(veri)
        elif yol == "/gorevler":
            try:
                veri = (KLASOR / "web" / "gorevler.html").read_bytes()
            except OSError:
                return self._json({"hata": "gorevler.html bulunamadı"}, 500)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(veri)
        elif yol in ("/api/gorevler", "/api/hatirlaticilar", "/api/gorevler/gecmis"):
            if self.headers.get("X-Ember") != "1":
                return self._json({"hata": "izin yok"}, 403)
            q = parse_qs(urlsplit(self.path).query)
            durum = (q.get("durum") or [None])[0]
            try:
                if yol == "/api/gorevler/gecmis":
                    raw_id = (q.get("id") or [""])[0]
                    gorev_id = int(raw_id)
                    if gorev_id < 1:
                        raise DepoHatasi("Görev numarası pozitif olmalı.")
                    if depo.gorev_getir(gorev_id) is None:
                        return self._json({"hata": "Görev bulunamadı."}, 404)
                    events = depo.islem_gecmisi("gorev", gorev_id, limit=100)
                    for event in events:
                        try:
                            event["ayrinti"] = json.loads(event.pop("ayrinti_json", "{}"))
                        except (TypeError, ValueError):
                            event["ayrinti"] = {}
                    self._json({"gecmis": events})
                elif yol == "/api/gorevler":
                    self._json({"gorevler": depo.gorevleri_listele(durum=durum)})
                else:
                    self._json({"hatirlaticilar": depo.hatirlaticilari_listele(durum=durum)})
            except (DepoHatasi, TypeError, ValueError) as exc:
                self._json({"hata": str(exc)}, 400)
        elif yol == "/nabiz":
            uzak = self._uzak_istegi()
            # Telefonun düzenli PWA nabzı masaüstü penceresi açıkmış gibi
            # sayılmamalı; aksi hâlde arka plan sürecinden masaüstüne dönülemez.
            yonetici_sorgusu = parse_qs(urlsplit(self.path).query).get("yonetici") == ["1"]
            if not uzak and not yonetici_sorgusu:
                D["son_nabiz"] = time.time()
                D["nabiz_goruldu"] = True
                D["kapanis"] = None
            # Mikrofon yalnızca bu bilgisayarın yerel oturumuna aittir: uzak istemciye ne
            # uyandırma sinyali ne de dinleyici ayrıntısı verilir.
            yerel_mik = None if uzak else uyanici_durumu()
            self._json({
                "ses": D["ses"], "ses_hata": D["ses_hata"], "ses_acik": D["ses_acik"],
                "anahtar": apiler.var_mi(), "aktif": D["aktif"],
                "mikrofon": "devre_disi" if uzak else yerel_mik.get("mod", "kapali"),
                "uyanici": yerel_mik,
                "uyan": None if uzak else dict(D["uyan"]),
                "uzak_erisim": uzak,
                "telefon_sesi": "tarayici_tts",
                "telefon_ses_metin": telefon_ses.hazir_mi() if uzak else None,
                "ses_hat_enabled": bool(ses_apis.tum().get("enabled")),
                "ses_mode": ses_apis.tum().get("voice_mode", "voice_chat"),
                "yonetim_yerel": True,
                "arka_plan": bool(D.get("arka_plan")),
            })
        elif yol == "/yerel/telemetri":
            if self._uzak_istegi() or self.headers.get("X-Ember") != "1":
                return self._json({"hata": "yalnızca yerel tanı"}, 403)
            self._json(_yerel_telemetri_gorunumu())
        elif yol == "/seviye":
            simdi = time.time()
            gec = simdi - seviye["t"]
            konusuyor = es is not None and (gec < 0.8 or es.ses_q.qsize() > 0)
            lv = min(1.0, seviye["v"] * 5.0) if gec < 0.2 else 0.0
            self._json({"lv": lv, "konusuyor": bool(konusuyor)})
        elif yol == "/apiler":
            if self.headers.get("X-Ember") != "1":
                return self._json({"hata": "izin yok"}, 403)
            self._json({"apiler": api_gorunum(), "kisisel_veri_modu": apiler.genel_kisisel_veri_modu()})
        elif yol == "/ses-apiler":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            self._json(ses_apis.gorunum())
        elif yol == "/agent-profilleri":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            try:
                self._json({"profiles": agent_profilleri.DEPO.listele()})
            except agent_profilleri.AgentProfilHatasi as exc:
                self._json({"hata": str(exc)}, 400)
        elif yol == "/agent-hafiza":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            q = parse_qs(urlsplit(self.path).query)
            profile_id = (q.get("profile_id") or [""])[0]
            try:
                profile = next((row for row in agent_profilleri.DEPO.listele() if row["id"] == profile_id), None)
                if profile is None:
                    return self._json({"hata": "Agent profili bulunamadı."}, 404)
                self._json({"profile_id": profile_id, "notes": agent_hafiza.listele(profile_id)})
            except agent_profilleri.AgentProfilHatasi as exc:
                self._json({"hata": str(exc)}, 400)
            except (agent_hafiza.AgentHafizaHatasi, OSError):
                self._json({"hata": "Agent hafızası okunamadı."}, 503)
        elif yol == "/agent-etkinlikleri":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            q = parse_qs(urlsplit(self.path).query)
            try:
                limit = int((q.get("limit") or [50])[0])
                if not 1 <= limit <= 50:
                    raise ValueError
                CORE.start_event_store()
                self._json({"events": agent_etkinlik.listele(limit)})
            except (TypeError, ValueError):
                self._json({"hata": "limit 1-50 arasında olmalı"}, 400)
            except (OSError, sqlite3.Error, RuntimeError):
                self._json({"hata": "agent etkinlik kaydı okunamadı"}, 503)
        elif yol == "/agent-yetki-durumu":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            self._json(agent_izin.durum_ozeti())
        elif yol == "/agent-onaylar":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            try:
                CORE.start_event_store()
                self._json({"approvals": agent_onay.listele()})
            except (OSError, sqlite3.Error, RuntimeError):
                self._json({"hata": "onay kuyruğu okunamadı"}, 503)
        elif yol == "/ses-kayitlari":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            q = parse_qs(urlsplit(self.path).query)
            try:
                self._json({"kayitlar": ses_kayit.listele((q.get("limit") or [50])[0])})
            except (TypeError, ValueError):
                self._json({"hata": "limit geçersiz"}, 400)
        elif yol in ("/combolar", "/gunluk"):
            if self.headers.get("X-Ember") != "1":
                return self._json({"hata": "izin yok"}, 403)
            self._json(combo.gorunum() if yol == "/combolar" else {"kayitlar": router.gunluk_gorunum()})
        elif yol == "/api/notifications":
            if self.headers.get("X-Ember") != "1":
                return self._json({"hata": "izin yok"}, 403)
            try:
                self._bildirim_merkezini_hazirla()
                q = parse_qs(urlsplit(self.path).query)
                limit = int((q.get("limit") or [50])[0])
                self._json(CORE.notification_list(limit=limit))
            except (ValueError, RuntimeError) as exc:
                self._json({"hata": str(exc)}, 400)
        elif yol == "/araclar":
            if self.headers.get("X-Ember") != "1" or self._uzak_istegi():
                return self._json({"hata": "izin yok"}, 403)      # araç ayrıntıları yalnızca yerel pencereye
            self._json(araclar.durum() if araclar else {"hata": "araç katmanı yüklenemedi"})
        elif yol == "/gecmis":
            if self.headers.get("X-Ember") != "1":
                return self._json({"hata": "izin yok"}, 403)
            self._json([{"r": "k" if g["role"] == "user" else "e", "m": g["content"]} for g in gecmis])
        else:
            self._json({"hata": "yok"}, 404)

    def _reddedilen_govdeyi_at(self, uzunluk, *, en_fazla=1_048_576):
        """Küçük reddedilmiş POST gövdesini içerik olarak saklamadan tüket."""
        if uzunluk < 0 or uzunluk > en_fazla:
            self.close_connection = True
            return
        kalan = uzunluk
        try:
            eski_zaman_asimi = self.connection.gettimeout()
        except OSError:
            self.close_connection = True
            return
        son_zaman = time.monotonic() + 1.0
        try:
            while kalan:
                kalan_zaman = son_zaman - time.monotonic()
                if kalan_zaman <= 0:
                    self.close_connection = True
                    return
                try:
                    self.connection.settimeout(
                        kalan_zaman if eski_zaman_asimi is None else min(kalan_zaman, eski_zaman_asimi)
                    )
                    parca = self.rfile.read(min(65_536, kalan))
                except OSError:
                    self.close_connection = True
                    return
                if not parca:
                    self.close_connection = True
                    return
                kalan -= len(parca)
        finally:
            if not self.close_connection:
                try:
                    self.connection.settimeout(eski_zaman_asimi)
                except OSError:
                    self.close_connection = True

    def _post_govdesini_iceriksiz_tuket(self, *, en_fazla=65_536):
        """Reddedilen/eylemsiz POST gövdesini sınırlı bellekte tüket, içeriği saklama."""
        if self.headers.get("Transfer-Encoding"):
            self._reddedilen_govdeyi_at(-1, en_fazla=en_fazla)
            return
        try:
            uzunluk = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            uzunluk = -1
        self._reddedilen_govdeyi_at(uzunluk, en_fazla=en_fazla)

    def _reddedilen_post_yanitla(self, nesne, kod=403, *, en_fazla=65_536):
        self._post_govdesini_iceriksiz_tuket(en_fazla=en_fazla)
        return self._json(nesne, kod)

    def _ses_metin(self):
        """Telefondan gelen ham PCM16/16 kHz kaydı yerel Vosk ile metne çevirir (yalnız bellekte)."""
        try:
            uzunluk = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            uzunluk = -1
        if uzunluk <= 0 or uzunluk > telefon_ses.EN_FAZLA_BAYT:
            # HTTP katmanında okunabilecek kadar küçük reddedilen gövdeleri tüket ki
            # Windows soketi yanıtı göndermeden sıfırlamasın. 1 MiB üstünde bağlantıyı kapat.
            if uzunluk > telefon_ses.EN_FAZLA_BAYT:
                if uzunluk <= 1_048_576:
                    kalan = uzunluk
                    while kalan:
                        parca = self.rfile.read(min(65_536, kalan))
                        if not parca:
                            break
                        kalan -= len(parca)
                else:
                    self.close_connection = True
            return self._json({"hata": "Kayıt boyutu geçersiz (en fazla 30 sn)."}, 413 if uzunluk > 0 else 400)
        if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/octet-stream":
            # Boyutu sınır içinde olan reddedilmiş gövdeyi tüket; HTTP keep-alive
            # akışında kalan ses baytları sonraki isteği bozmasın.
            self._reddedilen_govdeyi_at(uzunluk)
            return self._json({"hata": "application/octet-stream bekleniyor"}, 415)
        veri = self.rfile.read(uzunluk)
        try:
            result = ses_router.transcribe_and_clean(veri)
            if result["cleaner_fallback"]:
                gunluge("ses temizleyici fallback", result["cleaner_provider"], result["cleaner_ms"], "ms")
            try:
                ses_kayit.kaydet(result["raw_text"], result["text"], "telefon", result["stt_provider"],
                                 result["stt_ms"], result["cleaner_provider"], result["cleaner_ms"])
            except Exception as exc:
                gunluge("ses transcript kaydı başarısız", type(exc).__name__)
            return self._json({"metin": result["text"], "ses_modu": ses_apis.tum().get("voice_mode", "voice_chat"),
                               "stt_ms": result["stt_ms"], "temizleme_ms": result["cleaner_ms"]})
        except telefon_ses.SesHatasi as e:
            return self._json({"hata": e.mesaj}, e.kod)
        except ses_router.SesRouterHatasi as e:
            return self._json({"hata": str(e)}, 503)

    def do_POST(self):
        if not self._host_tamam():
            return self._reddedilen_post_yanitla({"hata": "host"}, 403)
        yol = self.path.split("?")[0]
        if not self._kaynak_tamam():
            return self._reddedilen_post_yanitla({"hata": "kaynak doğrulanamadı"}, 403)
        if self._uzak_yonetim_engeli(yol, "POST"):
            return self._reddedilen_post_yanitla(
                {"hata": "Bu işlem yalnızca bilgisayardan yapılabilir."}, 403,
            )
        if yol == "/kapat":
            self._post_govdesini_iceriksiz_tuket()
            # Yerel masaüstü sekmesi kapanınca uzak erişim sunucusunu öldürme.
            if not self._uzak_istegi() and not remote_access.is_enabled():
                D["kapanis"] = time.time() + 6
            return self._json({"tamam": True})
        if yol == "/yerel/kapat":
            if self._uzak_istegi():
                return self._reddedilen_post_yanitla({"hata": "yalnızca yerel yönetim"}, 403)
            self._post_govdesini_iceriksiz_tuket()
            D["kapanis"] = time.time() + 1
            return self._json({"tamam": True})
        if self.headers.get("X-Ember") != "1":
            max_body = 1_048_576 if yol == "/ses-metin" else 65_536
            return self._reddedilen_post_yanitla({"hata": "izin yok"}, 403, en_fazla=max_body)
        if yol == "/ses-metin":
            return self._ses_metin()
        try:
            uzunluk = int(self.headers.get("Content-Length") or 0)
            if uzunluk < 0:
                return self._json({"hata": "geçersiz içerik uzunluğu"}, 400)
            if uzunluk > 1_048_576:
                self.close_connection = True
                return self._json({"hata": "istek gövdesi en fazla 1 MB olabilir"}, 413)
            govde = json.loads(self.rfile.read(uzunluk) or b"{}")
            if not isinstance(govde, dict):
                return self._json({"hata": "JSON nesnesi bekleniyor"}, 400)
        except Exception:
            return self._json({"hata": "bozuk istek"}, 400)

        if yol == "/sor":
            agent_profile_id = govde.get("agent_profile_id")
            if agent_profile_id is not None and not isinstance(agent_profile_id, str):
                return self._json({"hata": "geçersiz agent profili"}, 400)
            return self._sor(str(govde.get("mesaj", "")).strip(), agent_profile_id or None)
        if yol.startswith("/ses-apiler/"):
            if self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            return self._ses_api_islem(yol[len("/ses-apiler/"):], govde)
        if yol.startswith("/agent-profilleri/"):
            if self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            return self._agent_profil_islem(yol[len("/agent-profilleri/"):], govde)
        if yol.startswith("/agent-hafiza/"):
            if self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            try:
                profile_id = govde.get("profile_id")
                profile = next((row for row in agent_profilleri.DEPO.listele()
                                if row["id"] == profile_id), None)
                if profile is None:
                    return self._json({"hata": "Agent profili bulunamadı."}, 404)
                action = yol[len("/agent-hafiza/"):]
                if action == "ekle":
                    note = agent_hafiza.not_ekle(profile_id, govde.get("text"))
                    return self._json({"note": note})
                if action == "sil":
                    deleted = agent_hafiza.not_sil(profile_id, govde.get("id"))
                    return self._json({"tamam": deleted})
                return self._json({"hata": "Agent hafıza işlemi geçersiz."}, 404)
            except agent_profilleri.AgentProfilHatasi as exc:
                return self._json({"hata": str(exc)}, 400)
            except agent_hafiza.AgentHafizaHatasi as exc:
                return self._json({"hata": str(exc)}, 400)
            except OSError:
                return self._json({"hata": "Agent hafızası kaydedilemedi."}, 503)
        if yol.startswith("/agent-onaylar/"):
            if self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            parcalar = yol[len("/agent-onaylar/"):].split("/")
            if len(parcalar) != 2 or parcalar[1] not in {"onayla", "reddet", "iptal"}:
                return self._json({"hata": "onay işlemi geçersiz"}, 404)
            try:
                CORE.start_event_store()
                if parcalar[1] == "iptal":
                    sonuc = agent_onay.iptal_et(parcalar[0])
                else:
                    sonuc = agent_onay.karar_ver(parcalar[0], approve=parcalar[1] == "onayla")
                return self._json(sonuc)
            except agent_onay.OnayHatasi as exc:
                return self._json({"hata": str(exc)}, 409)
            except agent_onay.OnayDenetimHatasi as exc:
                return self._json({"hata": str(exc)}, 503)
            except (OSError, sqlite3.Error, RuntimeError):
                return self._json({"hata": "Onay öncesi denetim kaydı yazılamadı; işlem başlatılmadı."}, 503)
        if yol.startswith("/veri-onaylar/"):
            if self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            parcalar = yol[len("/veri-onaylar/"):].split("/")
            if len(parcalar) != 2 or parcalar[1] not in {"onayla", "reddet"}:
                return self._json({"hata": "veri onay işlemi geçersiz"}, 404)
            try:
                sonuc = veri_onay.karar_ver(parcalar[0], approve=parcalar[1] == "onayla")
                return self._json(sonuc)
            except veri_onay.VeriOnayHatasi as exc:
                return self._json({"hata": str(exc)}, 409)
            except veri_onay.VeriOnayDenetimHatasi:
                return self._json({"hata": "Onay kararı kaydedilemedi; istek gönderilmedi."}, 503)
        if yol == "/ses-kayitlari/sil":
            if self._uzak_istegi():
                return self._json({"hata": "yalnızca yerel yönetim"}, 403)
            return self._json({"tamam": True, "silinen": ses_kayit.sil_tumu()})
        if yol == "/uyan":
            return self._uyan(govde)
        if yol == "/mikrofon":
            if not isinstance(govde.get("acik"), bool):
                return self._json({"tamam": False, "hata": "'acik' alanı true ya da false olmalı."}, 400)
            acik = govde["acik"]
            mikrofon_kontrol_yaz(acik)
            if acik:
                uyandirici_baslat()
            gunluge("mikrofon arayüzden", "açıldı" if acik else "kapatıldı")
            return self._json({"tamam": True, "acik": acik, "uyanici": uyanici_durumu()})
        if yol == "/ses/yenile":
            if D["ses"] == "hazir" and es is not None:
                return self._json({"tamam": True, "ses": "hazir", "mesaj": "Ses motoru zaten hazır."})
            if D["ses"] != "yukleniyor":
                D["ses"] = "yukleniyor"
                D["ses_hata"] = ""
                ses_yenilemeyi_baslat()
            return self._json({"tamam": True, "ses": "yukleniyor", "mesaj": "EMA Lightning yeniden başlatılıyor."})
        if yol == "/ses":
            if D["ses"] == "yukleniyor":
                return self._json({
                    "hata": "Ses motoru yükleniyor; hazır olduğunda yeniden deneyin.",
                    "ses": D["ses"], "ses_hata": D["ses_hata"], "ses_acik": D["ses_acik"],
                }, 409)
            if D["ses_acik"]:
                D["ses_acik"] = False
                if es is not None:             # çalan cümleyi hemen sustur; sonraki cümleler gonder() içinde elenir
                    es.iptal.set()             # iptal bayrağı cevap sonunda temizlenir
            else:
                etkin, tts_rotasi = _tts_rotasi()
                D["ses_acik"] = True
                if (_ema_tts_rotada(etkin, tts_rotasi)
                        and (D["ses"] != "hazir" or es is None)):
                    D["ses"] = "yukleniyor"
                    D["ses_hata"] = ""
                    ses_yenilemeyi_baslat()
            return self._json({"ses_acik": D["ses_acik"], "ses": D["ses"]})
        if yol == "/araclar/yenile":
            if self._uzak_istegi() or not araclar:
                return self._json({"hata": "izin yok"}, 403)
            araclar.arka_planda_baslat()
            return self._json({"tamam": True})
        if yol == "/sifirla":
            if D["aktif"]:
                dur.set()
            D["nesil"] += 1
            gecmis.clear()
            D["gecmis_kisisel"] = False
            return self._json({"tamam": True})
        if yol.startswith("/api/notifications/"):
            try:
                self._bildirim_merkezini_hazirla()
                if yol == "/api/notifications/read":
                    all_unread = govde.get("all") is True
                    notification_id = None if all_unread else int(govde.get("id", 0))
                    changed = CORE.notification_mark_read(notification_id, all_unread=all_unread)
                    return self._json({"tamam": True, "updated": changed})
                if yol == "/api/notifications/dismiss":
                    changed = CORE.notification_dismiss(int(govde.get("id", 0)))
                    return self._json({"tamam": changed})
                if yol == "/api/notifications/settings":
                    settings = govde.get("settings", {})
                    if not isinstance(settings, dict):
                        return self._json({"hata": "settings nesne olmalı"}, 400)
                    updated = CORE.notification_update_settings(settings)
                    return self._json({"tamam": True, "settings": updated})
                return self._json({"hata": "yok"}, 404)
            except (ValueError, RuntimeError, TypeError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol == "/api/gorevler":
            try:
                etiketler = govde.get("etiketler", [])
                if not isinstance(etiketler, list):
                    raise DepoHatasi("Etiketler liste biçiminde olmalı.")
                parent_id = govde.get("parent_id")
                if parent_id is not None and (not isinstance(parent_id, int) or isinstance(parent_id, bool)):
                    raise DepoHatasi("Üst görev kimliği tam sayı olmalı.")
                g = depo.gorev_ekle(
                    baslik=govde.get("baslik", ""),
                    aciklama=govde.get("aciklama", ""),
                    oncelik=int(govde.get("oncelik", 3)),
                    son_tarih=govde.get("son_tarih"),
                    proje=govde.get("proje"),
                    etiketler=etiketler,
                    parent_id=parent_id,
                )
                return self._json({"tamam": True, "gorev": g})
            except (DepoHatasi, TypeError, ValueError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol == "/api/gorevler/durum":
            try:
                g = depo.gorev_durumunu_guncelle(int(govde.get("id")), str(govde.get("durum", "")))
                return self._json({"tamam": True, "gorev": g})
            except (DepoHatasi, TypeError, ValueError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol == "/api/gorevler/arsivle":
            try:
                g = depo.gorev_arsivle(int(govde.get("id")))
                return self._json({"tamam": True, "gorev": g})
            except (DepoHatasi, TypeError, ValueError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol == "/api/hatirlaticilar":
            try:
                h = depo.hatirlatici_ekle(
                    baslik=govde.get("baslik", ""),
                    zaman=govde.get("hatirlatma", ""),
                    gorev_id=int(govde["gorev_id"]) if govde.get("gorev_id") not in (None, "") else None,
                )
                return self._json({"tamam": True, "hatirlatici": h})
            except (DepoHatasi, TypeError, ValueError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol == "/api/hatirlaticilar/durum":
            try:
                h = depo.hatirlatici_durumunu_guncelle(int(govde.get("id")), str(govde.get("durum", "")))
                return self._json({"tamam": True, "hatirlatici": h})
            except (DepoHatasi, TypeError, ValueError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol == "/api/hatirlaticilar/ertele":
            try:
                h = depo.hatirlatici_ertele(int(govde.get("id")), govde.get("hatirlatma", ""))
                return self._json({"tamam": True, "hatirlatici": h})
            except (DepoHatasi, TypeError, ValueError) as exc:
                return self._json({"hata": str(exc)}, 400)
        if yol.startswith("/apiler/"):
            return self._api_islem(yol[8:], govde)
        if yol.startswith("/combolar/"):
            return self._combo_islem(yol[10:], govde)
        return self._json({"hata": "yok"}, 404)

    def _api_islem(self, islem, govde):
        """API yönetimi: ekle, guncelle, sil, ac, tasi, dene. Hata kuralları apiler.py'de."""
        kimlik = str(govde.get("id", ""))
        dene = bool(govde.get("dene", True))
        try:
            if islem == "veri_ayari":
                mod = apiler.genel_kisisel_veri_modu_yaz(govde.get("kisisel_veri_modu"))
                return self._json({"tamam": True, "kisisel_veri_modu": mod})
            if islem == "ekle":
                e = apiler.ekle(govde, dene)
                return self._json({"tamam": True, "id": e["id"]})
            if islem == "guncelle":
                apiler.guncelle(kimlik, govde, dene)
            elif islem == "sil":
                apiler.sil(kimlik)
                combo.api_sil(kimlik)               # combo'larda artık olmayan düğüm kalmasın
                router.SOGUMA.pop(kimlik, None)
                router.SOGUMA_NEDEN.pop(kimlik, None)
                router.DURUM.pop(kimlik, None)
            elif islem == "ac":
                apiler.aktif_yap(kimlik, bool(govde.get("aktif")))
            elif islem == "tasi":
                apiler.tasi(kimlik, -1 if govde.get("yon", 1) < 0 else 1)
            elif islem in ("modeller", "modeller_dene"):
                anahtar = str(govde.get("anahtar") or "").strip()
                if not anahtar and kimlik:           # düzenlerken anahtar alanı boşsa kayıtlıyı kullan
                    kayit = next((x for x in apiler.tum() if x["id"] == kimlik), None)
                    anahtar = (kayit or {}).get("anahtar", "")
                adres = str(govde.get("adres") or "")
                if islem == "modeller":
                    return self._json({"tamam": True, "modeller": apiler.model_listesi(adres, anahtar)})
                idler = govde.get("idler") if isinstance(govde.get("idler"), list) else []
                return self._json({"tamam": True, "sonuclar": apiler.modelleri_dene(adres, anahtar, idler)})
            elif islem == "dene":
                e = next((x for x in apiler.tum() if x["id"] == kimlik), None)
                if e is None:
                    return self._json({"hata": "API bulunamadı."}, 404)
                tamam, mesaj = apiler.dene_et(e)
                router.SOGUMA.pop(kimlik, None)     # elle denendi; soğuma bekletmesin
                router.DURUM[kimlik] = {"tamam": tamam, "kod": 200 if tamam else 0,
                                        "ayrinti": "" if tamam else mesaj, "t": time.time()}
                return self._json({"tamam": tamam, "mesaj": mesaj})
            else:
                return self._json({"hata": "yok"}, 404)
        except apiler.ApiHatasi as h:
            return self._json({"hata": str(h), "yine_de": h.dene}, 400)
        except OSError:
            return self._json({"hata": "Yerel API veya gizlilik ayarı kaydedilemedi."}, 503)
        return self._json({"tamam": True})

    def _ses_api_islem(self, islem, govde):
        """Ses rolü sağlayıcılarını ana chat API/router deposundan ayrı yönetir."""
        try:
            if islem == "ekle":
                row = ses_apis.saglayici_ekle(govde)
                return self._json({"tamam": True, "saglayici": row})
            if islem == "guncelle":
                row = ses_apis.saglayici_guncelle(str(govde.get("id", "")), govde)
                return self._json({"tamam": True, "saglayici": row})
            if islem == "sil":
                ses_apis.saglayici_sil(str(govde.get("id", "")))
            elif islem == "rota":
                return self._json({"tamam": True, "ayarlar": ses_apis.rota_ata(
                    str(govde.get("rol", "")), govde.get("sira"))})
            elif islem == "ayarlar":
                return self._json({"tamam": True, "ayarlar": ses_apis.ayar_guncelle(govde)})
            elif islem == "test":
                provider_id = str(govde.get("id", ""))
                result = ses_router.saglayici_testi(
                    provider_id, ema_ready=(D.get("ses") == "hazir" and es is not None))
                return self._json(result)
            elif islem not in ("sil",):
                return self._json({"hata": "yok"}, 404)
            return self._json({"tamam": True})
        except (ses_apis.SesApiHatasi, apiler.ApiHatasi) as exc:
            return self._json({"hata": str(exc)}, 400)

    def _agent_profil_islem(self, islem, govde):
        """Agent profillerini yönetir ve izinli sınırlarla tek görev çalıştırır."""
        try:
            if islem == "kaydet":
                incoming = govde.get("profile")
                if isinstance(incoming, dict) and incoming.get("id"):
                    current = next((row for row in agent_profilleri.DEPO.listele()
                                    if row["id"] == incoming["id"]), None)
                    authority_fields = (
                        "enabled", "approval_tools", "memory_scope", "model_policy",
                        "allow_subagents", "subagent_profiles", "allow_paid_subagents",
                        "max_subagents", "max_depth", "max_output_tokens", "max_duration_seconds",
                    )
                    authority_changed = current is not None and any(
                        incoming.get(key, current.get(key)) != current.get(key) for key in authority_fields
                    )
                    if authority_changed:
                        agent_onay.iptal_profil(current["id"])
                        if not agent_calistir.iptal_profil(current["id"]):
                            return self._json({"hata": "Agent görevi iptal sinyalini alıyor; bitince profili tekrar kaydedin."}, 409)
                profile = agent_profilleri.DEPO.kaydet(incoming)
                return self._json({"tamam": True, "profile": profile})
            if islem == "sil":
                profile_id = str(govde.get("id", ""))
                if not any(row["id"] == profile_id for row in agent_profilleri.DEPO.listele()):
                    return self._json({"hata": "Agent profili bulunamadı."}, 404)
                agent_onay.iptal_profil(profile_id)
                if not agent_calistir.iptal_profil(profile_id):
                    return self._json({"hata": "Agent görevi iptal sinyalini alıyor; bitince profili tekrar silin."}, 409)
                agent_hafiza.profili_sil(profile_id)
                deleted = agent_profilleri.DEPO.sil(profile_id)
                if not deleted:
                    return self._json({"hata": "Agent profili bulunamadı."}, 404)
                return self._json({"tamam": True})
            if islem == "calistir":
                if not kilit.acquire(blocking=False):
                    return self._json({"hata": "Ember başka bir görev yürütüyor; agent görevi başlatılmadı."}, 409)
                D["aktif"] = True
                try:
                    result = agent_calistir.calistir(str(govde.get("profile_id", "")), govde.get("task"))
                    return self._json(result)
                finally:
                    D["aktif"] = False
                    kilit.release()
            return self._json({"hata": "bilinmeyen agent profili işlemi"}, 404)
        except agent_profilleri.AgentProfilHatasi as exc:
            return self._json({"hata": str(exc)}, 400)
        except agent_hafiza.AgentHafizaHatasi as exc:
            return self._json({"hata": str(exc)}, 409)
        except agent_onay.OnayHatasi as exc:
            return self._json({"hata": str(exc)}, 409)
        except agent_onay.OnayDenetimHatasi as exc:
            return self._json({"hata": str(exc)}, 503)
        except OSError:
            return self._json({"hata": "Agent profili özel hafızası silinemedi."}, 503)
        except agent_calistir.AgentCalistirmaHatasi as exc:
            return self._json({"hata": str(exc)}, exc.status)

    def _combo_islem(self, islem, govde):
        """Combo yönetimi: ekle, guncelle, sil, rota. Hata kuralları combo.py'de."""
        kimlik = str(govde.get("id", ""))
        try:
            if islem == "ekle":
                return self._json({"tamam": True, "id": combo.ekle(govde)["id"]})
            if islem == "guncelle":
                combo.guncelle(kimlik, govde)
            elif islem == "sil":
                combo.sil(kimlik)
            elif islem == "rota":
                combo.rota_ata(str(govde.get("sinif", "")), str(govde.get("combo") or ""))
            else:
                return self._json({"hata": "yok"}, 404)
        except combo.ComboHatasi as h:
            return self._json({"hata": str(h)}, 400)
        return self._json({"tamam": True})

    def _uyan(self, govde):
        """Yerel uyandırıcıdan (ember_uyanici.py) ya da Ctrl+Alt+E kısayolundan gelen sinyal.

        Uzak istemciler bu uca erişemez (_uzak_yonetim_engeli). Tür: ac | ad | dur | kisayol |
        mikrofon_ac | mikrofon_kapat. Ham ses burada yoktur; yalnızca tanınmış kısa metin gelir.
        """
        tur = str(govde.get("tur", ""))
        komut = str(govde.get("komut", "")).strip()[:500]
        simdi = time.time()
        sayfa = bool(D["nabiz_goruldu"] and D["kapanis"] is None and simdi - D["son_nabiz"] < 90)
        konusuyor = konusuyor_mu()

        def sayfayi_hazirla():
            if sayfa:
                threading.Thread(target=pencere_one_getir, daemon=True).start()
            else:
                D["kapanis"] = None
                D["canli"] = simdi              # pencere açılana dek sunucu yaşasın

        if tur == "ac":
            sayfayi_hazirla()
            return self._json({"sayfa": sayfa, "konusuyor": konusuyor})
        if tur == "dur":
            if konusuyor or D["aktif"]:
                dur.set()                       # çalan/üretilen cevabı kes
            return self._json({"sayfa": sayfa, "konusuyor": konusuyor})
        if tur == "kisayol" and (konusuyor or D["aktif"]):
            dur.set()                           # konuşurken kısayol: önce sustur
            return self._json({"sayfa": sayfa, "konusuyor": konusuyor})
        if tur in ("ad", "kisayol"):
            if tur == "ad" and konusuyor:
                # EMBER kendi sesini ya da hoparlörden gelen sesi "Ember" diye duymuş olabilir.
                return self._json({"sayfa": sayfa, "konusuyor": True, "yoksayildi": True})
            if komut:
                raw_command = komut
                cleaned = ses_router.clean_transcript(raw_command)
                komut = cleaned["text"]
                if cleaned["fallback"]:
                    gunluge("uyandırıcı temizleyici fallback", cleaned["provider"], cleaned["ms"], "ms")
                try:
                    ses_kayit.kaydet(raw_command, komut, "uyandirici", "vosk-wake", 0,
                                     cleaned["provider"], cleaned["ms"])
                except Exception as exc:
                    gunluge("ses transcript kaydı başarısız", type(exc).__name__)
            D["uyan"] = {"n": D["uyan"]["n"] + 1, "komut": komut, "t": simdi}
            sayfayi_hazirla()
            return self._json({"sayfa": sayfa, "konusuyor": False})
        if tur in ("mikrofon_ac", "mikrofon_kapat"):
            mikrofon_kontrol_yaz(tur == "mikrofon_ac")
            return self._json({"tamam": True})
        return self._json({"hata": "bilinmeyen uyandırma türü"}, 400)

    def _sor(self, mesaj, agent_profile_id=None):
        if not mesaj:
            return self._json({"hata": "boş mesaj"}, 400)
        if agent_profile_id and self._uzak_istegi():
            return self._json({"hata": "Agent profilleri yalnızca yerel sohbette kullanılabilir."}, 403)
        dur.set()                       # çalışan cevap varsa sussun, sıra yeni mesajda
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        bagli = [True]

        def yaz(olay):
            if not bagli[0]:
                return False
            try:
                self.wfile.write(("data: " + json.dumps(olay, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
                return True
            except OSError:
                bagli[0] = False
                dur.set()
                return False

        with kilit:
            dur.clear()
            D["aktif"] = True
            D["uzak"] = self._uzak_istegi()
            try:
                cevapla(mesaj, yaz, agent_profile_id=agent_profile_id)
            except Exception:
                gunluge("cevap hatası:\n" + traceback.format_exc())
                yaz({"o": "hata", "d": ember.hata_cumlesi_sec(), "teknik": "iç hata, günlüğe bak", "kod": 0})
            finally:
                D["aktif"] = False
                D["uzak"] = False
                dur.clear()


# ---------------------------------------------------------------------------
# Pencere ve yaşam döngüsü
# ---------------------------------------------------------------------------
def tarayici_ac(adres):
    adaylar = []
    for ad in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        taban = os.environ.get(ad)
        if taban:
            adaylar += [Path(taban) / "Microsoft/Edge/Application/msedge.exe",
                        Path(taban) / "Google/Chrome/Application/chrome.exe"]
    adaylar += [shutil.which(x) for x in ("msedge", "chrome", "google-chrome", "chromium")]
    for yol in adaylar:
        if yol and Path(yol).exists():
            try:
                subprocess.Popen([
                    str(yol), f"--app={adres}", f"--user-data-dir={VERI / 'pencere'}",
                    "--window-size=1120,800", "--no-first-run", "--no-default-browser-check",
                    "--disable-features=Translate",
                ])
                return
            except Exception:
                gunluge("tarayıcı açılamadı:\n" + traceback.format_exc())
    webbrowser.open(adres)


def mikrofon_kontrol_yaz(acik):
    """Uyandırıcı sürecine mikrofonu aç/kapat isteği gönderir."""
    try:
        yol = VERI / "mikrofon_kontrol.json"
        gecici = yol.with_suffix(".tmp")
        gecici.write_text(json.dumps({"acik": bool(acik), "t": time.time()}), encoding="utf-8")
        os.replace(gecici, yol)
    except OSError as e:
        gunluge("mikrofon kontrol dosyası yazılamadı:", repr(e))


def mikrofon_tercihi_acik():
    """Mikrofon yalnızca yerel ayarda açıkça etkinleştirildiyse açılsın."""
    try:
        ayar = json.loads((VERI / "mikrofon_kontrol.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return False
    return isinstance(ayar, dict) and ayar.get("acik") is True


def uyandirici_tercihini_uygula():
    """İlk açılışta mikrofonu kapalı kaydet; saklanan açık tercihini uygula."""
    yol = VERI / "mikrofon_kontrol.json"
    if not yol.exists():
        mikrofon_kontrol_yaz(False)
    if not mikrofon_tercihi_acik():
        return False
    return uyandirici_baslat()


def uyandirici_portu_kullaniliyor():
    """8766 kilidi başka bir uyandırıcı sürecinde tutuluyorsa ikinci kopyayı başlatma."""
    kilit = socket.socket()
    try:
        kilit.bind(("127.0.0.1", 8766))
        return False
    except OSError:
        return True
    finally:
        kilit.close()


def eski_uyandirici_temizle():
    """Eski sürümün 8766 kilidini tutup yeni mikrofon komutlarını görmezden gelmesini düzelt."""
    if os.name != "nt":
        return False
    komut = (
        "$ErrorActionPreference='SilentlyContinue'; "
        "$p=Get-CimInstance Win32_Process | Where-Object { "
        "($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and "
        "$_.CommandLine -and $_.CommandLine -match 'ember_uyanici\\.py' }; "
        "$p | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; "
        "Start-Sleep -Milliseconds 400; 'done'"
    )
    try:
        sonuc = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", komut],
            capture_output=True, text=True, timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        time.sleep(0.2)
        return not uyandirici_portu_kullaniliyor()
    except Exception as e:
        gunluge("eski uyandırıcı otomatik kapatılamadı:", repr(e))
        return False


def uyandirici_baslat():
    """Yerel dinleyiciyi (ember_uyanici.py) bu EMBER'e bağlı yardımcı süreç olarak başlatır.

    Yalnızca Windows'ta ve yalnızca bu bilgisayarda çalışır. Aynı sürümde bir dinleyici zaten çalışıyorsa
    (ör. UYANICI_KUR.bat ile açılışta başlatılmış) dokunmaz. Eski sürüm süreçler kapatılıp yenisi açılır.
    Dönüş: dinleyici çalışıyor ya da başlatıldı mı. Mikrofonun açık olup olmadığını kontrol dosyası belirler.
    """
    if os.name != "nt":
        return False
    if uyandirici_portu_kullaniliyor():
        d = uyanici_durumu()
        if d.get("calisiyor") and int(d.get("surum", 0)) >= 3:
            return True
        if not eski_uyandirici_temizle():
            gunluge("eski uyandırıcı kapatılamadı; yenisi başlatılmadı")
            return False
    pyw = Path(sys.executable).with_name("pythonw.exe")
    py = pyw if pyw.exists() else Path(sys.executable)
    try:
        subprocess.Popen([str(py), str(Path(__file__).with_name("ember_uyanici.py")), "--yonetilen"],
                         cwd=str(Path(__file__).resolve().parent),
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        gunluge("uyandırıcı başlatıldı")
        return True
    except Exception:
        gunluge("uyandırıcı başlatılamadı:\n" + traceback.format_exc())
        return False


def uyanici_durumu():
    """Mikrofonun gerçek durumunu yardımcı sürecin yarım saniyelik durum dosyasından okur."""
    try:
        d = json.loads((VERI / "uyanici_durum.json").read_text(encoding="utf-8"))
        if time.time() - float(d.get("t", 0)) > 5:
            return {"calisiyor": False, "mikrofon_acik": False, "mod": "kapali", "ayrinti": "Dinleyici başlatılmadı"}
        return {
            "calisiyor": True,
            "surum": int(d.get("surum", 0) or 0),
            "mod": d.get("mod", "kapali"),
            "ayrinti": d.get("ayrinti", ""),
            "teknik": d.get("teknik", ""),
            "mikrofon_acik": bool(d.get("mikrofon_acik", d.get("mod") == "ses")),
            "mikrofon_isteniyor": bool(d.get("mikrofon_isteniyor", d.get("mikrofon_acik", False))),
            "komut_bekliyor": bool(d.get("komut_bekliyor", False)),
            "cihaz": d.get("cihaz", ""),
            "ornekleme_hizi": int(d.get("ornekleme_hizi", 0) or 0),
            "kanal_sayisi": int(d.get("kanal_sayisi", 0) or 0),
            "ses_bicimi": d.get("ses_bicimi", ""),
            "ses_seviyesi": float(d.get("ses_seviyesi", 0.0) or 0.0),
            "son_ses": float(d.get("son_ses", 0.0) or 0.0),
        }
    except (OSError, ValueError, TypeError):
        return {"calisiyor": False, "mikrofon_acik": False, "mod": "kapali", "ayrinti": "Dinleyici başlatılmadı"}


def port_dolu():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.5):
            return True
    except OSError:
        return False


def _sunucuyu_kapat(sunucu):
    """HTTP dinleyicisini kapat; hata olsa da sonraki servis kapanışını sürdür."""
    if sunucu is None:
        return
    try:
        sunucu.shutdown()
    except Exception as exc:
        gunluge("HTTP sunucusu durdurma hatası:", type(exc).__name__)
    try:
        sunucu.server_close()
    except Exception as exc:
        gunluge("HTTP soketi kapatma hatası:", type(exc).__name__)


def bekci(sunucu=None):
    """Yerel pencere modunda boşta kapanır; uzak erişim etkinse arka planda yaşar."""
    while True:
        time.sleep(1)
        simdi = time.time()
        if D["kapanis"] and simdi > D["kapanis"]:
            break
        if D.get("arka_plan"):
            if not remote_access.is_enabled():
                break
            continue
        if remote_access.is_enabled():
            # Yerel Edge penceresi kapansa da telefon erişimi için sunucu açık kalır.
            continue
        if D["nabiz_goruldu"] and simdi - max(D["son_nabiz"], D["canli"]) > 120:
            break
        if not D["nabiz_goruldu"] and simdi - max(D["basla"], D["canli"]) > 90:
            break
    gunluge("kapanıyor")
    _sunucuyu_kapat(sunucu)
    try:
        CORE.stop_telemetry()
    except Exception:
        gunluge("telemetri kapanış hatası:\n" + traceback.format_exc())
    os._exit(0)


def zaten_calisiyor():
    """Sunucu zaten varsa yeni kopya açmaz: pencere varsa öne getirtir, yoksa yalnızca pencereyi açar."""
    sayfa = False
    try:
        r = urllib.request.Request(ADRES + "/uyan", json.dumps({"tur": "ac"}).encode("utf-8"),
                                   {"Content-Type": "application/json", "X-Ember": "1"})
        sayfa = bool(json.loads(urllib.request.urlopen(r, timeout=2).read()).get("sayfa"))
    except Exception:
        pass
    if not sayfa:
        tarayici_ac(ADRES)


def main():
    ember.env_yukle()
    if port_dolu():             # zaten çalışıyor: ikinci sunucu açma
        if D.get("arka_plan"):
            return 0
        return zaten_calisiyor()
    try:
        sunucu = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    except OSError:             # aynı anda iki kopya açıldı; kaybeden ötekine yaslanır
        time.sleep(0.5)
        return zaten_calisiyor()
    sunucu.daemon_threads = True
    try:
        hatirlatici = CORE.start_reminders(
            db_path=VERI / "ember_core.db", task_db_path=VERI / "ember_asistan.db",
        )
        gunluge("yerel hatırlatıcı servisi", hatirlatici.get("running"), hatirlatici.get("interval_seconds"), "sn")
    except Exception:
        gunluge("hatırlatıcı servisi başlatılamadı:\n" + traceback.format_exc())
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    if D.get("arka_plan"):
        # Düşük RAM'li Windows makinelerde arka plan telefonu için yerel TTS modelini yükleme.
        D["ses"] = "devre_disi"
        D["ses_acik"] = False
    atexit.register(CORE.stop_telemetry)
    if os.name == "nt":
        try:
            telemetri = CORE.start_telemetry(interval_seconds=30)
            gunluge("sistem telemetrisi", telemetri.get("status"), telemetri.get("interval_seconds"), "sn")
        except Exception:
            gunluge("telemetri başlatılamadı:\n" + traceback.format_exc())
    # MCP sunucuları uygulama açılışında değil, araç katmanı ilk kez gerektiğinde başlatılır.
    dinleyici = uyandirici_tercihini_uygula()
    gunluge("sunucu hazır; uyandırıcı", "çalışıyor" if dinleyici else "başlatılmadı", ADRES,
            "arka plan" if D.get("arka_plan") else "masaüstü")
    if not D.get("arka_plan"):
        tarayici_ac(ADRES)
    bekci(sunucu)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        gunluge("başlatma hatası:\n" + traceback.format_exc())
