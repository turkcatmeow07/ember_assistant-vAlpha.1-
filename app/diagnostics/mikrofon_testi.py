# -*- coding: utf-8 -*-
"""EMBER mikrofon tanısı.

5 saniye boyunca seçilen giriş aygıtından örnek alır, yalnızca ses düzeyini ölçer.
Ses kaydı diske yazılmaz ve hiçbir yere gönderilmez. Uygun aygıt seçilirse adı
EMBER'in mikrofon_ayarlari.json dosyasına kaydedilir.
"""
import json
import sys
import time
from pathlib import Path

K = Path(__file__).resolve().parent.parent
AYAR = K / "data" / "mikrofon_ayarlari.json"


def _main():
    print("=" * 68)
    print("EMBER MİKROFON TESTİ")
    print("5 saniyelik testte ses kaydı saklanmaz; yalnızca ses seviyesi ölçülür.")
    print("=" * 68)
    print("Python:", sys.version.split()[0], "|", sys.executable)

    try:
        import numpy as np
        import sounddevice as sd
    except Exception as e:
        print("[HATA] Ses paketleri yüklenemedi:", repr(e))
        print("Çözüm: KUR.bat dosyasını çalıştırın.")
        return 2

    try:
        print("PortAudio:", sd.get_portaudio_version())
        hostlar = sd.query_hostapis()
        aygitlar = list(sd.query_devices())
    except Exception as e:
        print("[HATA] Windows ses altyapısı okunamadı:", repr(e))
        return 3

    try:
        varsayilan = sd.default.device
        varsayilan = varsayilan[0] if isinstance(varsayilan, (tuple, list)) else varsayilan
        varsayilan = int(varsayilan) if varsayilan is not None else -1
    except Exception:
        varsayilan = -1

    girisler = []
    print("\nBulunan ses giriş aygıtları:")
    for i, a in enumerate(aygitlar):
        if int(a.get("max_input_channels", 0)) < 1:
            continue
        hi = int(a.get("hostapi", -1))
        host = hostlar[hi]["name"] if 0 <= hi < len(hostlar) else "bilinmeyen sürücü"
        marker = "  [VARSAYILAN]" if i == varsayilan else ""
        print(f"  {i}: {a['name']} | {host} | {a['default_samplerate']:.0f} Hz | {a['max_input_channels']} kanal{marker}")
        girisler.append((i, a, host))

    if not girisler:
        print("\n[HATA] PortAudio hiçbir mikrofon/giriş aygıtı listelemedi.")
        print("Windows Ayarlar > Gizlilik ve güvenlik > Mikrofon bölümünü kontrol edin.")
        return 4

    secili = next((x for x in girisler if x[0] == varsayilan), girisler[0])
    try:
        cevap = input(f"\nTest edilecek aygıt numarası (Enter = {secili[0]}): ").strip()
    except EOFError:
        cevap = ""
    if cevap:
        try:
            no = int(cevap)
            secili = next(x for x in girisler if x[0] == no)
        except (ValueError, StopIteration):
            print("[HATA] Böyle bir giriş aygıtı numarası yok.")
            return 5

    no, bilgi, host = secili
    yerel_hz = int(round(float(bilgi.get("default_samplerate", 48000))))
    hizlar = []
    for hz in (16000, yerel_hz, 48000, 44100, 32000, 22050):
        if hz < 8000 or hz > 192000 or hz in hizlar:
            continue
        hizlar.append(hz)

    en_cok_kanal = max(1, min(2, int(bilgi.get("max_input_channels", 1))))
    bicimler = []
    for kanal in (1, 2):
        if kanal > en_cok_kanal:
            continue
        for dtype in ("int16", "float32"):
            for hz in hizlar:
                try:
                    sd.check_input_settings(device=no, channels=kanal, dtype=dtype, samplerate=hz)
                    bicimler.append((hz, kanal, dtype))
                except Exception:
                    pass
    for kanal in (1, 2):
        if kanal <= en_cok_kanal:
            for dtype in ("int16", "float32"):
                aday = (yerel_hz, kanal, dtype)
                if 8000 <= yerel_hz <= 192000 and aday not in bicimler:
                    bicimler.append(aday)

    print(f"\nSeçilen: {bilgi['name']} ({host})")
    print("Denenecek biçimler:", ", ".join(f"{hz} Hz / {ch} kanal / {dt}" for hz, ch, dt in bicimler))
    print("Birazdan 5 saniye boyunca normal ses tonuyla konuşun. 'Ember' diyebilirsiniz.")
    print("Ses yalnızca RAM'de ölçülür; kaydedilmez.\n")

    acildi = False
    son_hata = None
    for hz, kanal, dtype in bicimler:
        degerler = {"max": 0.0, "toplam": 0.0, "adet": 0}

        def callback(indata, frames, zaman, status):
            if status:
                degerler["status"] = str(status)
            if dtype == "float32":
                arr = np.frombuffer(indata, dtype=np.float32)
                arr = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)
            else:
                arr = np.frombuffer(indata, dtype=np.int16)
            if kanal > 1 and arr.size:
                kullanilabilir = arr.size - (arr.size % kanal)
                arr = arr[:kullanilabilir].astype(np.int32).reshape(-1, kanal).mean(axis=1).astype(np.int16)
            arr = arr.astype(np.float32)
            if arr.size:
                rms = float(np.sqrt(np.mean(arr * arr)) / 32768.0)
                degerler["max"] = max(degerler["max"], rms)
                degerler["toplam"] += rms
                degerler["adet"] += 1

        try:
            with sd.RawInputStream(device=no, samplerate=hz, blocksize=0,
                                   dtype=dtype, channels=kanal, callback=callback, latency="high"):
                print(f"[TAMAM] Mikrofon {hz} Hz / {kanal} kanal / {dtype} ile açıldı. Konuşun...", flush=True)
                sd.sleep(5000)
            ort = degerler["toplam"] / max(1, degerler["adet"])
            print(f"[SONUÇ] Ortalama ses seviyesi: {ort:.4f} | En yüksek: {degerler['max']:.4f}")
            if degerler.get("status"):
                print("[UYARI] Sürücü bildirimi:", degerler["status"])
            AYAR.parent.mkdir(exist_ok=True)
            AYAR.write_text(json.dumps({"cihaz_adi": str(bilgi["name"]), "host_api": host,
                                        "son_test_kanal": kanal, "son_test_bicim": dtype,
                                        "son_test_hz": hz}, ensure_ascii=False, indent=2), encoding="utf-8")
            acildi = True
            if degerler["max"] < 0.001:
                print("[UYARI] Akış açıldı ama 5 saniyede belirgin ses algılanmadı.")
                print("Windows giriş düzeyini ve doğru mikrofonu seçtiğinizi kontrol edin.")
            else:
                print("[BAŞARILI] Ses girişi alınıyor. Seçilen mikrofon EMBER için kaydedildi.")
            break
        except Exception as e:
            son_hata = e
            print(f"[DENENİYOR] {hz} Hz / {kanal} kanal / {dtype} açılamadı: {type(e).__name__}: {e}")

    if not acildi:
        print("\n[HATA] Seçilen mikrofon hiçbir uygun örnekleme hızında açılamadı.")
        print("Son teknik hata:", repr(son_hata))
        print("Diğer giriş aygıtlarından birini seçerek yeniden deneyin.")
        return 6

    print("\nTanı tamamlandı. Bu pencerenin tüm çıktısını destek için paylaşabilirsiniz.")
    return 0


class CiftCikti:
    """Tanı çıktısını hem ekrana hem de yerel log dosyasına yazar."""
    def __init__(self, ekran, dosya):
        self.ekran = ekran
        self.dosya = dosya

    def write(self, metin):
        self.ekran.write(metin)
        self.dosya.write(metin)
        self.dosya.flush()
        return len(metin)

    def flush(self):
        self.ekran.flush()
        self.dosya.flush()


def main():
    log_yolu = K / "data" / "mikrofon_tani.log"
    log_yolu.parent.mkdir(parents=True, exist_ok=True)
    eski_stdout = sys.stdout
    try:
        with log_yolu.open("w", encoding="utf-8") as log:
            sys.stdout = CiftCikti(eski_stdout, log)
            print("Tanı raporu dosyası:", log_yolu)
            return _main()
    finally:
        sys.stdout = eski_stdout


if __name__ == "__main__":
    raise SystemExit(main())
