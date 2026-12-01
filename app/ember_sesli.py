# -*- coding: utf-8 -*-
"""EMBER + EMA Lightning, akışlı sürüm: cevap yazılırken cümle cümle seslendirilir."""
import json
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.request

import numpy as np
import sounddevice as sd

import apiler
import ember
import router
from ingilizce_norm import ingilizce_duzelt, virgulde_bol

tts = None
ses_acik = True
metin_q = queue.Queue()
ses_q = queue.Queue()
bitti = threading.Event()
iptal = threading.Event()
ilk_ses = [None]

BOLUCU = re.compile(r"(?<=[.!?…])\s+|\n+")


def llm_akis(mesaj, gecmis):
    try:
        yield from router.akis_denetimli(mesaj, gecmis, kanal="speech")
    except router.RouterHatasi as h:
        raise RuntimeError(str(h))


def uretici():
    """Cümleleri alır, EMA ile sese çevirir."""
    while True:
        cumle = metin_q.get()
        if cumle is None:
            ses_q.put(None)
            continue
        if iptal.is_set():
            continue
        try:
            for parca in tts.stream(cumle):
                if iptal.is_set():
                    break
                ses_q.put(parca)
        except Exception as e:
            print(f"\n  [ses hatası: {e}]")


def calici(akim):
    """Hazır sesi hoparlöre yazar."""
    while True:
        parca = ses_q.get()
        if parca is None:
            bitti.set()
            continue
        if iptal.is_set():
            continue
        if ilk_ses[0] is None:
            ilk_ses[0] = time.time()
        veri = np.asarray(parca, dtype="float32").reshape(-1, 1)
        for i in range(0, len(veri), 12000):
            if iptal.is_set():
                break
            akim.write(veri[i:i + 12000])


def sesi_yukle():
    global tts
    from ema_lightning import EMA
    print("EMA yükleniyor...")
    tts = EMA()
    try:
        import torch
        if torch.cuda.is_available():
            tts = tts.lightning()
    except Exception:
        pass
    print("Isınıyor...")
    for _ in tts.stream("Çevrimiçiyim, efendim."):
        pass
    akim = sd.OutputStream(samplerate=48000, channels=1, dtype="float32", latency="low")
    akim.start()
    threading.Thread(target=uretici, daemon=True).start()
    threading.Thread(target=calici, args=(akim,), daemon=True).start()
    print("Ses hazır.\n")


def cevapla(mesaj, gecmis):
    """Cevabı akıtır; yazar ve seslendirir. Tam metni döndürür (hata olursa None)."""
    t0 = time.time()
    ilk_ses[0] = None
    durum = {"kod": False, "gonderildi": False}
    tam = ""
    tampon = ""
    ilk_metin = None

    def gonder(parca):
        parca = parca.strip()
        if not parca or not ses_acik:
            return
        n = parca.count("```")
        if n:
            if n % 2 == 1:
                durum["kod"] = not durum["kod"]
            return
        if durum["kod"]:
            return
        durum["gonderildi"] = True
        metin_q.put(ingilizce_duzelt(parca))

    print("EMBER: ", end="", flush=True)
    hata = None
    try:
        for d in llm_akis(mesaj, gecmis):
            if ilk_metin is None:
                ilk_metin = time.time() - t0
            print(d, end="", flush=True)
            tam += d
            tampon += d
            parcalar = BOLUCU.split(tampon)
            tampon = parcalar[-1]
            for p in parcalar[:-1]:
                gonder(p)
            if not durum["gonderildi"]:
                b = virgulde_bol(tampon)
                if b:
                    gonder(b[0])
                    tampon = b[1]
        gonder(tampon)
    except KeyboardInterrupt:
        iptal.set()
        print("\n  [kesildi]")
    except Exception as e:
        hata = e

    metin_q.put(None)
    bitti.wait()
    bitti.clear()
    iptal.clear()

    if hata is not None:
        print()
        kod = getattr(hata, "kod", 0)
        cumle = ember.hata_cumlesi_sec(kod, ember.hata_bekleme(str(hata)))
        print("EMBER: " + cumle)
        print(f"  [teknik: {ember.teknik_ozet(str(hata), kod)}]\n")
        if ses_acik:
            gonder(cumle)
            metin_q.put(None)
            bitti.wait()
            bitti.clear()
        return None

    ilk_ses_sn = (ilk_ses[0] - t0) if ilk_ses[0] else None
    ek = f", ilk ses {ilk_ses_sn:.1f} sn" if ilk_ses_sn is not None else ""
    print(f"\n  [ilk metin {ilk_metin or 0:.1f} sn{ek}]\n")
    return tam


def sohbet():
    global ses_acik
    gecmis = []
    print("EMBER, akışlı sesli sürüm. Komutlar: /ses, /sifirla, /anahtar, /cik")
    print("Konuşurken Ctrl+C sesi keser.\n")
    while True:
        try:
            mesaj = input("Sen: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not mesaj:
            continue
        if mesaj in ("/cik", "/exit"):
            break
        if mesaj == "/sifirla":
            gecmis.clear()
            print("Konuşma sıfırlandı.\n")
            continue
        if mesaj == "/anahtar":
            ember.anahtar_iste()
            continue
        if mesaj == "/ses":
            ses_acik = not ses_acik
            print("Ses açık.\n" if ses_acik else "Ses kapalı.\n")
            continue

        tam = cevapla(mesaj, gecmis)
        if tam:
            gecmis.append({"role": "user", "content": mesaj})
            gecmis.append({"role": "assistant", "content": tam})
            gecmis[:] = gecmis[-ember.EN_FAZLA_GECMIS:]


def main():
    ember.env_yukle()
    if not apiler.var_mi():
        if not ember.anahtar_iste():
            return
    try:
        sesi_yukle()
    except Exception as e:
        print(f"Ses yüklenemedi: {e}")
        return
    sohbet()


if __name__ == "__main__":
    main()
