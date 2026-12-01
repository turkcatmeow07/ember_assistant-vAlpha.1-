# -*- coding: utf-8 -*-
r"""
EMBER uyandırıcı tanı aracı. UYANICI.bat yerine bunu pencereli Python ile çalıştır:
    python app\diagnostics\uyanici_tani.py
(Sanal ortam kullanıyorsan: .venv\\Scripts\\python app\diagnostics\uyanici_tani.py)

Ne yapar: paketleri, modeli, mikrofonu, EMBER sunucusunu ve Ctrl+Alt+E kısayolunu sırayla dener;
ardından 40 sn mikrofonu dinler ve Vosk'un DUYDUĞU her şeyi ekrana yazar. Böylece "Ember" deyince
tanıyıcının ne duyduğunu ve zincirin nerede koptuğunu görürsün. Kendisi uyandırıcı gibi davranır, bu yüzden
çalışan uyandırıcı varsa önce onu kapat (Görev Yöneticisi -> pythonw.exe -> Görevi sonlandır).
"""
import json
import os
import queue
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

K = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(K))
ADRES = "http://127.0.0.1:8765"


def say(ok, metin):
    print(("[TAMAM] " if ok else "[SORUN] ") + metin, flush=True)


def post(yol, govde):
    r = urllib.request.Request(ADRES + yol, json.dumps(govde).encode("utf-8"),
                               {"Content-Type": "application/json", "X-Ember": "1"})
    return json.loads(urllib.request.urlopen(r, timeout=3).read())


print("Python:", sys.version.split()[0], "|", sys.executable)

# 1) Başka uyandırıcı çalışıyor mu? (port 8766 kilidi)
k = socket.socket()
try:
    k.bind(("127.0.0.1", 8766))
    k.close()
    say(True, "Başka uyandırıcı çalışmıyor.")
except OSError:
    say(False, "Başka bir uyandırıcı çalışıyor (port 8766 dolu). Eski sürüm olabilir. Görev Yöneticisi'nde "
               "pythonw.exe'leri sonlandırıp bunu yeniden çalıştır.")

# 2) EMBER sunucusu
try:
    with urllib.request.urlopen(ADRES + "/nabiz", timeout=3) as f:
        n = json.loads(f.read())
    say(True, f"EMBER sunucusu yanıt veriyor. uyan sayacı: {n.get('uyan')}  uyanıcı durumu: {n.get('uyanici')}")
    if "uyan" not in n:
        say(False, "Sunucu 'uyan' alanını vermiyor: EMBER ESKİ KODLA çalışıyor. EMBER'i kapatıp yeniden aç.")
except Exception as e:
    say(False, f"EMBER sunucusuna ulaşılamadı ({e!r}). EMBER.bat ile aç.")

# 3) Paketler, model, mikrofon
try:
    from vosk import KaldiRecognizer, Model, SetLogLevel
    import sounddevice as sd
    say(True, "vosk ve sounddevice kurulu.")
except Exception as e:
    say(False, f"Paket yok: {e!r}")
    sys.exit(1)

yol = K / "vosk_model"
if not yol.is_dir():
    adaylar = [d for d in K.glob("vosk-model*") if d.is_dir()]
    yol = adaylar[0] if adaylar else None
say(bool(yol), f"Model klasörü: {yol}")
if not yol:
    sys.exit(1)
try:
    asil = sd.query_devices(kind="input")
    say(True, f"Varsayılan mikrofon: {asil['name']}  (örnekleme {asil['default_samplerate']:.0f} Hz)")
except Exception as e:
    say(False, f"Mikrofon yok ya da izin verilmemiş: {e!r}")
    sys.exit(1)

# 4) Kısayol
if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    def kisayol():
        u = ctypes.windll.user32
        if not u.RegisterHotKey(None, 1, 0x2 | 0x1 | 0x4000, 0x45):
            say(False, f"Ctrl+Alt+E kaydedilemedi (hata {ctypes.windll.kernel32.GetLastError()}; 1409 = başka "
                       "uygulama kullanıyor).")
            return
        say(True, "Ctrl+Alt+E kayıtlı. Şimdi bas; aşağıda 'KISAYOL BASILDI' görmelisin.")
        msg = wintypes.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:
                print(">>> KISAYOL BASILDI", flush=True)
                try:
                    print("    sunucu yanıtı:", post("/uyan", {"komut": "", "tur": "kisayol"}), flush=True)
                except Exception as e:
                    print("    sunucuya gönderilemedi:", repr(e), flush=True)

    threading.Thread(target=kisayol, daemon=True).start()
    time.sleep(0.5)

# 5) 40 sn canlı dinleme
from ad_bul import adi_bul          # noqa: E402
from uyan_akis import UyanAkisi     # noqa: E402

akis = UyanAkisi()
SetLogLevel(-1)
rec = KaldiRecognizer(Model(str(yol)), 16000)
q = queue.Queue(maxsize=400)
print("\n40 sn dinliyorum. 'Ember' de, sonra 'Ember saat kaç' de. Duyduklarım:\n", flush=True)
son_kismi = ""
bitis = time.time() + 40
with sd.RawInputStream(samplerate=16000, blocksize=2000, dtype="int16", channels=1,
                       callback=lambda v, *a: q.put_nowait(bytes(v)) if not q.full() else None):
    while time.time() < bitis:
        try:
            parca = q.get(timeout=1)
        except queue.Empty:
            continue
        if rec.AcceptWaveform(parca):
            metin = json.loads(rec.Result()).get("text", "")
            if metin:
                print(f"  duydum: {metin!r}  -> ad_bul: {adi_bul(metin)}", flush=True)
            eylemler = akis.son(metin)
        else:
            kismi = json.loads(rec.PartialResult()).get("partial", "")
            if kismi and kismi != son_kismi:
                son_kismi = kismi
                print(f"    (yarım: {kismi!r})", flush=True)
            eylemler = akis.kismi(kismi)
        for e in eylemler:
            try:
                print(f"  >>> EYLEM {e} -> sunucu:", post("/uyan", {"komut": e.komut, "tur": e.tur}), flush=True)
            except Exception as ex:
                print("  >>> sunucuya gönderilemedi:", repr(ex), flush=True)
print("\nBitti. Çıktının tamamını kopyalayıp bana gönder.")
