# -*- coding: utf-8 -*-
import sys

import sounddevice as sd
from ema_lightning import EMA

from ingilizce_norm import ingilizce_duzelt, ingilizce_tam

print("EMA yükleniyor...")
tts = EMA()
mod = "tr"


def soyle(metin):
    norm = ingilizce_tam(metin) if mod == "en" else ingilizce_duzelt(metin)
    print("  okunan: " + norm)
    konusma = tts.say(norm)
    sd.play(konusma.audio, konusma.sample_rate)
    sd.wait()


args = sys.argv[1:]
if args and args[0] == "--en":
    mod = "en"
    args = args[1:]

if args:
    soyle(" ".join(args))
else:
    print("Komutlar: /en (tamamen İngilizce mod), /tr (Türkçe içinde İngilizce kelime modu), /cik")
    print(f"Mod: {mod}\n")
    while True:
        try:
            m = input(f"[{mod}] Cümle: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if m in ("/cik", "/exit"):
            break
        if m in ("/en", "/tr"):
            mod = m[1:]
            print(f"Mod: {mod}\n")
            continue
        if m:
            soyle(m)
