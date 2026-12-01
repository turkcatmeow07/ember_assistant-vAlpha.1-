# -*- coding: utf-8 -*-
"""
EMBER uyandırıcı. Arka planda mikrofonu dinler; "Ember", "Hey Ember" (ya da tanıyıcının "amber", "ambar" gibi duyduğu
biçimler) duyunca EMBER'i başlatır ya da uyandırır ve adın ardından söylenen komutu sayfaya iletir.
Ses işleme çevrimdışıdır (Vosk); karar mantığı uyan_akis.py ve ad_bul.py içindedir.

Kısayol: Ctrl+Alt+E (Windows) aynı işi sesli komutsuz yapar; EMBER konuşuyorsa susturur. Mikrofon ya da ses modeli
olmasa da kısayol çalışır.

Kurulum: KUR.bat (Vosk'u, sounddevice'ı ve Türkçe modeli kurar). Başlatma: UYANICI.bat.
Açılışta otomatik için bir kez scripts/windows/UYANICI_KUR.bat. Günlük: data/uyanici.log
"""
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

K = Path(__file__).resolve().parent
os.chdir(K)
sys.path.insert(0, str(K))
VERI = K / "data"
VERI.mkdir(exist_ok=True)

G = VERI / "uyanici.log"
try:
    if G.exists() and G.stat().st_size > 500_000:
        G.unlink()
    sys.stdout = sys.stderr = open(G, "a", encoding="utf-8", buffering=1)
except Exception:
    pass

from uyan_akis import Eylem, UyanAkisi  # noqa: E402

ADRES = "http://127.0.0.1:8765"
KILIT_PORT = 8766                       # aynı anda tek uyandırıcı çalışsın
MIKROFON_SURUMU = 3                     # eski, kontrol dosyasını tanımayan dinleyicileri ayırt et
DURUM_DOSYASI = VERI / "uyanici_durum.json"
KONTROL_DOSYASI = VERI / "mikrofon_kontrol.json"
MIKROFON_AYARLARI = VERI / "mikrofon_ayarlari.json"

KUYRUK = queue.Queue()                  # sunucuya gidecek eylemler
DURUM = {"mod": "kapali", "ayrinti": "mikrofon kapalı"}
AKIS = UyanAkisi()
MIKROFON_ETKIN = threading.Event()      # kullanıcının mikrofon için verdiği aç/kapat isteği
AKIM_AKTIF = threading.Event()           # PortAudio akışı gerçekten açıldıysa set edilir
SES_SEVIYESI = [0.0]
SON_SES = [0.0]
CIKIS = threading.Event()
KOMUT_AKTIF_T = [0.0]                   # uyandırma algılandıktan sonra arayüz birkaç sn komut modunu gösterir
YONETILEN = "--yonetilen" in sys.argv  # arayüz açtıysa, arayüz kapanınca yardımcı da kapansın


def kontrol_yaz(acik):
    """Arayüz ve kısayol için istenen mikrofon durumunu atomik olarak kaydeder."""
    try:
        KONTROL_DOSYASI.parent.mkdir(parents=True, exist_ok=True)
        gecici = KONTROL_DOSYASI.with_suffix(".tmp")
        gecici.write_text(json.dumps({"acik": bool(acik), "t": time.time()}), encoding="utf-8")
        os.replace(gecici, KONTROL_DOSYASI)
    except OSError as e:
        gunluge("mikrofon kontrolü yazılamadı:", repr(e))


def kontrol_oku():
    try:
        d = json.loads(KONTROL_DOSYASI.read_text(encoding="utf-8"))
        return bool(d.get("acik", False))
    except (OSError, ValueError, TypeError):
        return False


def baslangic_tercihini_uygula():
    """İlk çalıştırmada mikrofonu kapalı bırak; yalnız açık bir tercihi uygula."""
    if "--mic-on" in sys.argv:
        kontrol_yaz(True)
    elif not KONTROL_DOSYASI.exists():
        kontrol_yaz(False)
    return kontrol_oku()


def gunluge(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def post(yol, govde, sure=2):
    r = urllib.request.Request(ADRES + yol, json.dumps(govde).encode("utf-8"),
                               {"Content-Type": "application/json", "X-Ember": "1"})
    return json.loads(urllib.request.urlopen(r, timeout=sure).read())


SON_BASLATMA = [0.0]
BAYAT = 60.0        # sn: bundan eski bir eylem artık anlamsız; sunucu hiç gelmediyse atılır


def baslat():
    """EMBER kapalıysa (ya da penceresi yoksa) başlatır. Sunucu çalışıyorsa ikinci kopya yeni sunucu açmaz;
    pencere yoksa yalnızca pencereyi açar. Art arda çağrılarda 15 sn'de bir kez çalışır."""
    if time.time() - SON_BASLATMA[0] < 15:
        return
    SON_BASLATMA[0] = time.time()
    pyw = Path(sys.executable).with_name("pythonw.exe")
    py = pyw if pyw.exists() else Path(sys.executable)
    subprocess.Popen([str(py), "ember_arayuz.pyw"], cwd=K, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    gunluge("EMBER başlatıldı")


def gonderici():
    """Eylemleri sırayla sunucuya iletir. Sunucu kapalıysa 'ad'/'kisayol' EMBER'i başlatır ve hazır olana dek bekler;
    komut kaybolmaz. Ses döngüsü bu yüzden hiç bloklanmaz. 'dur' sunucuyu başlatmaz. Sunucu açık ama pencere
    yoksa pencere açtırılır."""
    while True:
        zaman, e = KUYRUK.get()
        for _ in range(40):
            if time.time() - zaman > BAYAT:
                gunluge("eylem zaman aşımına uğradı:", e)
                break
            try:
                c = post("/uyan", {"komut": e.komut, "tur": e.tur})
                gunluge("sinyal", e.tur, repr(e.komut) if e.komut else "", "->", c)
                if e.tur != "dur" and not c.get("sayfa") and not c.get("konusuyor"):
                    baslat()            # sunucu var, pencere yok: ikinci kopya yalnızca pencereyi açar
                break
            except Exception:
                if e.tur == "dur":
                    break
                baslat()
                time.sleep(1)
        else:
            gunluge("sunucuya ulaşılamadı:", e)


def durum_yaz():
    """Arayüz gerçek PortAudio akışı açıldığında aktif gösterir; istek tek başına yeterli değildir."""
    while not CIKIS.is_set():
        isteniyor = MIKROFON_ETKIN.is_set()
        acik = AKIM_AKTIF.is_set()
        bekliyor = bool(acik and (AKIS.komut_bekle > time.time() or KOMUT_AKTIF_T[0] > time.time()))
        mod = DURUM.get("mod", "kapali")
        ayrinti = DURUM.get("ayrinti", "")
        if mod != "hata":
            if not isteniyor:
                mod, ayrinti = "kapali", "mikrofon kapalı"
            elif not acik:
                mod, ayrinti = "basliyor", "mikrofon akışı başlatılıyor"
            elif bekliyor:
                mod, ayrinti = "komut", "uyandırıldı; komut bekleniyor"
            else:
                mod = "dinliyor"
                cihaz = DURUM.get("cihaz", "mikrofon")
                hz = DURUM.get("ornekleme_hizi", 16000)
                ayrinti = f"{cihaz} · {hz} Hz · Ember uyandırma kelimesi bekleniyor"
        veri = {
            "t": time.time(), "surum": MIKROFON_SURUMU, "mod": mod, "ayrinti": ayrinti,
            "mikrofon_acik": acik, "mikrofon_isteniyor": isteniyor,
            "komut_bekliyor": bekliyor,
            "cihaz": DURUM.get("cihaz", ""),
            "ornekleme_hizi": DURUM.get("ornekleme_hizi", 0),
            "kanal_sayisi": DURUM.get("kanal_sayisi", 0),
            "ses_bicimi": DURUM.get("ses_bicimi", ""),
            "ses_seviyesi": round(float(SES_SEVIYESI[0]), 4),
            "son_ses": SON_SES[0],
            "teknik": DURUM.get("teknik", ""),
        }
        try:
            gecici = DURUM_DOSYASI.with_suffix(".tmp")
            gecici.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
            os.replace(gecici, DURUM_DOSYASI)
        except OSError:
            pass
        CIKIS.wait(0.25)


def kontrol_dongusu():
    """Arayüzden gelen aç/kapat isteğini dinler; yönetilen modda arayüz kapanınca çıkar."""
    son_nabiz = time.time()
    while not CIKIS.is_set():
        istek = kontrol_oku()
        if istek and not MIKROFON_ETKIN.is_set():
            MIKROFON_ETKIN.set()
            DURUM.update(mod="basliyor", ayrinti="mikrofon başlatılıyor")
            gunluge("mikrofon arayüz/kontrol isteğiyle açıldı")
        elif not istek and MIKROFON_ETKIN.is_set():
            MIKROFON_ETKIN.clear()
            DURUM.update(mod="kapali", ayrinti="mikrofon kapalı")
            gunluge("mikrofon kapatıldı")
        if YONETILEN:
            try:
                urllib.request.urlopen(ADRES + "/nabiz", timeout=0.5).close()
                son_nabiz = time.time()
            except Exception:
                if time.time() - son_nabiz > 12:
                    MIKROFON_ETKIN.clear()
                    DURUM.update(mod="kapali", ayrinti="EMBER kapandığı için mikrofon kapatıldı")
                    kontrol_yaz(False)
                    CIKIS.set()
                    break
        CIKIS.wait(0.25)


def kisayol_dinle():
    """Ctrl+Alt+E: EMBER'i uyandırır; Ctrl+Alt+M: gerçek mikrofon akışını açıp kapatır."""
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        MOD_ALT, MOD_CONTROL, MOD_NOREPEAT, VK_E, VK_M, WM_HOTKEY = 0x1, 0x2, 0x4000, 0x45, 0x4D, 0x0312
        if not u.RegisterHotKey(None, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_E):
            gunluge("Ctrl+Alt+E başka bir uygulamada kayıtlı; kısayol yok")
        if not u.RegisterHotKey(None, 2, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_M):
            gunluge("Ctrl+Alt+M başka bir uygulamada kayıtlı; mikrofon kısayolu yok")
        gunluge("kısayollar hazır: Ctrl+Alt+E uyandır / Ctrl+Alt+M mikrofon aç-kapat")
        msg = wintypes.MSG()
        while not CIKIS.is_set() and u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message != WM_HOTKEY:
                continue
            if msg.wParam == 1:
                AKIS.komut_bekle_ac()
                KUYRUK.put((time.time(), Eylem("", "kisayol")))
            elif msg.wParam == 2:
                acik = not MIKROFON_ETKIN.is_set()
                kontrol_yaz(acik)
                if acik:
                    MIKROFON_ETKIN.set()
                    DURUM.update(mod="basliyor", ayrinti="Ctrl+Alt+M ile açıldı")
                else:
                    MIKROFON_ETKIN.clear()
                    DURUM.update(mod="kapali", ayrinti="Ctrl+Alt+M ile kapatıldı")
                gunluge("Ctrl+Alt+M -> mikrofon", "açık" if acik else "kapalı")
    except Exception as e:
        gunluge("kısayollar kurulamadı:", repr(e))


def mikrofon_aygiti_bul(sd):
    """Önce kullanıcının seçtiği aygıtı, sonra Windows varsayılanını, sonra ilk giriş aygıtını seçer."""
    aygitlar = list(sd.query_devices())
    girisler = [(i, a) for i, a in enumerate(aygitlar) if int(a.get("max_input_channels", 0)) > 0]
    if not girisler:
        raise RuntimeError("PortAudio hiçbir ses giriş aygıtı bulamadı")

    tercih = ""
    tercih_host = ""
    try:
        ayar = json.loads(MIKROFON_AYARLARI.read_text(encoding="utf-8"))
        tercih = str(ayar.get("cihaz_adi", "")).strip()
        tercih_host = str(ayar.get("host_api", "")).strip().casefold()
    except (OSError, ValueError, TypeError):
        pass
    if tercih:
        hostlar = []
        try:
            hostlar = list(sd.query_hostapis())
        except Exception:
            pass
        # Aynı isimli aygıtlar (ör. WASAPI ve DirectSound) varsa önce testte seçilen sürücü.
        if tercih_host:
            for i, a in girisler:
                hi = int(a.get("hostapi", -1))
                host = str(hostlar[hi].get("name", "")).casefold() if 0 <= hi < len(hostlar) else ""
                if str(a.get("name", "")).casefold() == tercih.casefold() and host == tercih_host:
                    return i, a
        for i, a in girisler:
            if str(a.get("name", "")).casefold() == tercih.casefold():
                return i, a

    try:
        varsayilan = sd.default.device
        varsayilan = varsayilan[0] if isinstance(varsayilan, (tuple, list)) else varsayilan
        if varsayilan is not None and int(varsayilan) >= 0:
            for i, a in girisler:
                if i == int(varsayilan):
                    return i, a
    except (AttributeError, TypeError, ValueError, IndexError):
        pass
    return girisler[0]


def mikrofon_hiz_adaylari(sd, cihaz_no, bilgi):
    """Mono/int16 için desteklenen hızları bulur (geriye dönük test/uyumluluk)."""
    try:
        yerel = int(round(float(bilgi.get("default_samplerate", 48000))))
    except (TypeError, ValueError):
        yerel = 48000
    adaylar = []
    for hz in (yerel, 48000, 44100, 32000, 22050, 16000):
        if hz < 8000 or hz > 192000 or hz in adaylar:
            continue
        try:
            sd.check_input_settings(device=cihaz_no, channels=1, dtype="int16", samplerate=hz)
        except Exception:
            continue
        adaylar.append(hz)
    # Bazı sürücülerin check_input_settings kontrolü hatalı negatif verebilir;
    # aygıtın bildirdiği yerel hız son bir gerçek açılış denemesi olarak kalsın.
    if 8000 <= yerel <= 192000 and yerel not in adaylar:
        adaylar.append(yerel)
    return adaylar


def mikrofon_bicim_adaylari(sd, cihaz_no, bilgi):
    """Mono/stereo ve int16/float32 giriş biçimlerini deneyerek uyumlu seçenek üretir."""
    try:
        yerel = int(round(float(bilgi.get("default_samplerate", 48000))))
    except (TypeError, ValueError):
        yerel = 48000
    try:
        en_cok_kanal = max(1, min(2, int(bilgi.get("max_input_channels", 1))))
    except (TypeError, ValueError):
        en_cok_kanal = 1
    hizlar = []
    for hz in (yerel, 48000, 44100, 32000, 22050, 16000):
        if 8000 <= hz <= 192000 and hz not in hizlar:
            hizlar.append(hz)
    bicimler = []
    # En az dönüştürme gerektiren mono/int16 biçimi önceliklidir.
    for kanal in (1, 2):
        if kanal > en_cok_kanal:
            continue
        for dtype in ("int16", "float32"):
            for hz in hizlar:
                try:
                    sd.check_input_settings(device=cihaz_no, channels=kanal,
                                            dtype=dtype, samplerate=hz)
                    bicimler.append((hz, kanal, dtype))
                except Exception:
                    pass
    # Son çare: sürücü sorgusu yanlış negatif vermiş olsa bile bildirdiği yerel biçimi açmayı dene.
    for kanal in (1, 2):
        if kanal <= en_cok_kanal:
            for dtype in ("int16", "float32"):
                # Yalnızca bu kanal/biçim ailesi için hiçbir kontrol geçmediyse yerel hızı zorla dene.
                if not any(x[1] == kanal and x[2] == dtype for x in bicimler):
                    aday = (yerel, kanal, dtype)
                    if 8000 <= yerel <= 192000 and aday not in bicimler:
                        bicimler.append(aday)
    return bicimler


def pcm_mono_int16(veri, dtype, kanal, np):
    """PortAudio'nun int16/float32 ve mono/stereo çıktılarını mono int16 PCM'e dönüştürür."""
    if dtype == "float32":
        ham = np.frombuffer(veri, dtype=np.float32)
        ham = np.clip(ham, -1.0, 1.0) * 32767.0
        ham = ham.astype(np.int16)
    else:
        ham = np.frombuffer(veri, dtype=np.int16)
    if kanal > 1 and ham.size:
        kullanilabilir = ham.size - (ham.size % kanal)
        if kullanilabilir:
            ham = ham[:kullanilabilir].astype(np.int32).reshape(-1, kanal).mean(axis=1).astype(np.int16)
    return ham


def pcm_16k(veri, kaynak_hz, np):
    """Mikrofon PCM verisini Vosk için mono 16 kHz int16 biçimine çevirir."""
    ham = np.frombuffer(veri, dtype=np.int16)
    if ham.size == 0:
        return b""
    if int(kaynak_hz) == 16000:
        return bytes(veri)
    if kaynak_hz > 16000 and kaynak_hz % 16000 == 0:
        adim = int(kaynak_hz // 16000)
        n = ham.size // adim
        if n == 0:
            return b""
        # Basit kutu filtre + azaltma; konuşma tanıma için yeterli, ek DSP bağımlılığı yok.
        donusmus = ham[:n * adim].astype(np.int32).reshape(n, adim).mean(axis=1).astype(np.int16)
    else:
        hedef_n = max(1, int(round(ham.size * 16000.0 / float(kaynak_hz))))
        kaynak_x = np.arange(ham.size, dtype=np.float32)
        hedef_x = np.arange(hedef_n, dtype=np.float32) * (float(kaynak_hz) / 16000.0)
        donusmus = np.interp(hedef_x, kaynak_x, ham.astype(np.float32)).clip(-32768, 32767).astype(np.int16)
    return donusmus.tobytes()


def model_yolu():
    """vosk_model; ya da zip'ten çıkıp adı değiştirilmemiş vosk-model-* klasörü."""
    if (K / "vosk_model").is_dir():
        return K / "vosk_model"
    for d in sorted(K.glob("vosk-model*")):
        if d.is_dir():
            return d
    return None


def anlasilir_hata(e):
    """Ses giriş hatalarını kullanıcıya özgü ve yönlendirici biçimde açıklar."""
    if isinstance(e, FileNotFoundError):
        return "Türkçe ses modeli (vosk_model klasörü) bulunamadı"
    if isinstance(e, ImportError):
        return "Vosk, NumPy veya sounddevice ses paketi kurulu değil; KUR.bat dosyasını çalıştırın"
    metin = str(e).casefold()
    if "no default input device" in metin or "no input device" in metin:
        return "Windows varsayılan mikrofonunu bulamadı; MIKROFON_TEST.bat ile giriş aygıtını seçin"
    if "invalid sample rate" in metin or "sample rate" in metin:
        return "Mikrofonun örnekleme hızı açılamadı; MIKROFON_TEST.bat ile aygıtı kontrol edin"
    if "device unavailable" in metin or "unanticipated host error" in metin or "host error" in metin:
        return "Windows mikrofon akışını açamadı; başka bir uygulama aygıtı kullanıyor veya gizlilik izni engelliyor olabilir"
    if "permission" in metin or "access denied" in metin:
        return "Windows mikrofon erişimini engelledi; Windows Mikrofon Gizlilik ayarlarını kontrol edin"
    ad = type(e).__name__
    if ad in ("PortAudioError", "RuntimeError", "OSError") or "portaudio" in metin:
        return "Mikrofon giriş akışı açılamadı; MIKROFON_TEST.bat tanı raporu oluşturabilir"
    return "Ses dinleme başlatılamadı: " + str(e)[:160]



def _eylem_uygula(eylem):
    """Mikrofon komutlarını yerel olarak uygular; sıradan komutları EMBER'e yollar."""
    if eylem.tur == "mikrofon_kapat":
        kontrol_yaz(False)
        MIKROFON_ETKIN.clear()
        DURUM.update(mod="kapali", ayrinti="sesli komutla kapatıldı")
        gunluge("mikrofon sesli komutla kapatıldı")
        return
    if eylem.tur == "mikrofon_ac":
        # Bu sesli komut ancak uyandırıcı zaten mikrofonu dinliyorken ulaşabilir.
        # Tam kapalı mikrofonda yeniden açma için ekran düğmesi veya Ctrl+Alt+M gerekir.
        DURUM.update(mod="dinliyor", ayrinti="mikrofon zaten açık; uyandırma bekleniyor")
        gunluge("sesli açma isteği: mikrofon zaten açık")
        return
    if eylem.tur in ("ad", "kisayol"):
        KOMUT_AKTIF_T[0] = time.time() + 4.0
    KUYRUK.put((time.time(), eylem))


def ses_dongusu():
    """Varsayılan/tercih edilen aygıtı bulur, desteklenen hızda açar ve Vosk'a 16 kHz verir."""
    import numpy as np
    import sounddevice as sd
    from vosk import KaldiRecognizer, Model, SetLogLevel

    yol = model_yolu()
    if yol is None:
        raise FileNotFoundError("vosk_model klasörü yok; KUR.bat Türkçe modeli indirir")
    SetLogLevel(-1)
    rec = KaldiRecognizer(Model(str(yol)), 16000)
    cihaz_no, cihaz = mikrofon_aygiti_bul(sd)
    bicimler = mikrofon_bicim_adaylari(sd, cihaz_no, cihaz)
    if not bicimler:
        raise RuntimeError(f"{cihaz.get('name', 'Mikrofon')} için uygun mono/stereo ses biçimi bulunamadı")

    q = queue.Queue(maxsize=400)
    akim = None
    secilen_hz = None
    secilen_kanal = None
    secilen_dtype = None
    son_acma_hatasi = None

    def al(veri, kare, zaman_bilgisi, durum):
        if not MIKROFON_ETKIN.is_set():
            return
        try:
            ham = bytes(veri)
            if not ham or not secilen_hz or not secilen_kanal or not secilen_dtype:
                return
            mono = pcm_mono_int16(ham, secilen_dtype, secilen_kanal, np)
            SES_SEVIYESI[0] = min(
                1.0, float(np.sqrt(np.mean(mono.astype(np.float32) ** 2))) / 32768.0
            ) if mono.size else 0.0
            if mono.size:
                SON_SES[0] = time.time()
            pcm = pcm_16k(mono.tobytes(), secilen_hz, np)
            if pcm:
                q.put_nowait(pcm)
        except queue.Full:
            pass
        except Exception as e:
            DURUM["callback_hatasi"] = repr(e)[:180]

    # Windows sürücülerinde mono/stereo, int16/float32 ve örnekleme hızı desteği değişebilir.
    # Açılış her kombinasyonla gerçek olarak denenir; Vosk'a her durumda mono 16 kHz gönderilir.
    for hz, kanal, dtype in bicimler:
        deneme = None
        secilen_hz, secilen_kanal, secilen_dtype = hz, kanal, dtype
        try:
            deneme = sd.RawInputStream(
                device=cihaz_no, samplerate=hz, blocksize=0,
                dtype=dtype, channels=kanal, callback=al, latency="high",
            )
            deneme.start()
            akim = deneme
            break
        except Exception as e:
            son_acma_hatasi = e
            try:
                if deneme is not None:
                    deneme.close()
            except Exception:
                pass
            secilen_hz = secilen_kanal = secilen_dtype = None
    if akim is None:
        ozet = ", ".join(f"{hz}Hz/{kanal}ch/{dt}" for hz, kanal, dt in bicimler)
        raise RuntimeError(
            f"{cihaz.get('name', 'Mikrofon')} açılamadı. Denenen biçimler: {ozet}. "
            f"Son PortAudio hatası: {son_acma_hatasi!r}"
        ) from son_acma_hatasi

    AKIM_AKTIF.set()
    DURUM.update(
        mod="dinliyor", ayrinti="Mikrofon akışı aktif",
        cihaz=str(cihaz.get("name", f"Giriş {cihaz_no}")),
        ornekleme_hizi=secilen_hz, kanal_sayisi=secilen_kanal,
        ses_bicimi=secilen_dtype, teknik="", callback_hatasi="",
    )
    SES_SEVIYESI[0] = 0.0
    gunluge("gerçek mikrofon akışı açıldı:", cihaz_no, cihaz.get("name"),
             "hz:", secilen_hz, "kanal:", secilen_kanal, "biçim:", secilen_dtype)
    try:
        while MIKROFON_ETKIN.is_set():
            try:
                parca = q.get(timeout=0.5)
            except queue.Empty:
                if not akim.active and MIKROFON_ETKIN.is_set():
                    raise RuntimeError("PortAudio mikrofon akışını beklenmedik biçimde durdurdu")
                continue
            if rec.AcceptWaveform(parca):
                eylemler = AKIS.son(json.loads(rec.Result()).get("text", ""))
            else:
                eylemler = AKIS.kismi(json.loads(rec.PartialResult()).get("partial", ""))
            for e in eylemler:
                _eylem_uygula(e)
                if not MIKROFON_ETKIN.is_set():
                    break
    finally:
        AKIM_AKTIF.clear()
        SES_SEVIYESI[0] = 0.0
        try:
            akim.stop()
        except Exception:
            pass
        try:
            akim.close()
        except Exception:
            pass
        gunluge("mikrofon akışı kapandı")



def main():
    if "--enable-wake" in sys.argv:
        kontrol_yaz(True)                  # Windows açılışına uyandırıcı ekleme açık kullanıcı tercihidir
        return 0 if kontrol_oku() else 1
    MIKROFON_ETKIN.set() if baslangic_tercihini_uygula() else MIKROFON_ETKIN.clear()

    kilit = socket.socket()
    try:
        kilit.bind(("127.0.0.1", KILIT_PORT))
    except OSError:
        gunluge("uyandırıcı zaten çalışıyor")
        return
    for hedef in (gonderici, durum_yaz, kontrol_dongusu, kisayol_dinle):
        threading.Thread(target=hedef, daemon=True).start()
    son_hata = ""
    while not CIKIS.is_set():
        if not MIKROFON_ETKIN.wait(0.25):
            continue
        try:
            ses_dongusu()
            son_hata = ""
        except Exception as e:
            AKIM_AKTIF.clear()
            DURUM.update(mod="hata", ayrinti=anlasilir_hata(e), teknik=repr(e)[:300])
            if repr(e) != son_hata:
                gunluge("ses dinleme hatası:", repr(e))
                son_hata = repr(e)
            MIKROFON_ETKIN.clear()
            SES_SEVIYESI[0] = 0.0
            kontrol_yaz(False)              # hata halinde tekrar tekrar mikrofon açmayı deneme
            CIKIS.wait(0.5)


if __name__ == "__main__":
    raise SystemExit(main())
