# -*- coding: utf-8 -*-
"""
EMBER yanıt denetleyicisi. Davranış/kanal sözleşmelerinin kodla ölçülebilen alt kümesini kontrol eder.

    python kontrol.py test_sonuclari.txt     -> test dosyasındaki her cevabı denetler
    from kontrol import kontrol              -> kontrol(cevap) = sorun listesi (boşsa temiz)

Sen-kipi denetimi sezgiseldir: yakalar ama her zaman haklı çıkmaz, "şüpheli" diye okunmalı.
Modelleri karşılaştırırken aynı test setini her modelle çalıştırıp sorun sayısına bakmak yeterli.
"""
import re
import sys

SEN_KELIME = re.compile(r"\b(kendin\w*|senin\w*|sana|seni|dene|seç|başla|kur|bak|yap|git|gel|koy|yaz|aç|bırak|al)\b", re.I)
SEN_EK = re.compile(r"\b\w{3,}(?:sın|sin|sun|sün|dın|din|dun|dün|tın|tun|tün)\b", re.I)
SEN_MA = re.compile(r"\b\w{2,}(?:ma|me)n(?:ı|i|a|e)?\b", re.I)          # dinlenmen, planlamanı
SEN_ISTISNA = ("hemen", "zaman", "aman", "iman", "saman", "yaman", "düman", "duman", "roman", "uzman",
               "öğretmen", "kahraman", "alman", "yemen", "rahman")
YASAK_ACILIS = ("elbette", "tabii", "harika", "işte", "anladım", "üzgünüm", "nasıl yardımcı")
KOD_BLOGU = re.compile(r"```.*?```", re.S)


def kontrol(cevap):
    sorunlar = []
    kodsuz = KOD_BLOGU.sub("", cevap).strip()
    kod = "".join(KOD_BLOGU.findall(cevap))

    sen = {m.group(0).lower() for m in SEN_KELIME.finditer(kodsuz)}
    sen |= {m.group(0).lower() for m in SEN_EK.finditer(kodsuz)}
    sen |= {m.group(0).lower() for m in SEN_MA.finditer(kodsuz) if not m.group(0).lower().startswith(SEN_ISTISNA)}
    if sen:
        sorunlar.append("sen kipi şüphesi (" + ", ".join(sorted(sen)) + "), baştan sona siz kipiyle yazın")
    if re.search(r"\b(eval|exec)\s*\(", kod):
        sorunlar.append("kodda eval/exec var (yasak); ifade çözen kodda yalnızca ast modülüyle sayıları ve dört işlemi kabul edin")
    if kodsuz.lower().startswith(YASAK_ACILIS):
        sorunlar.append("yasak açılış: " + kodsuz.split()[0])
    # Hitap bir araçtır: kısa yanıtta bir, uzun yanıtta en çok iki kez (üç ve üstü mekanikleşmedir).
    if len(re.findall(r"\befendim\b", kodsuz, re.I)) > 2:
        sorunlar.append("efendim ikiden fazla")
    if re.search(r"^\s*(?:[-*•]\s|\d+[.)]\s|#+\s)|\*\*", kodsuz, re.M):
        sorunlar.append("sesle okunamayan biçim (madde, başlık ya da kalın)")
    if "!" in kodsuz:
        sorunlar.append("ünlem")
    if "even more brilliant" in kodsuz.lower():
        if "\n" in kodsuz:
            sorunlar.append("açılım satır başı olmadan tek akışta verilmeli")
        if "beklenenden bile daha parlak" not in kodsuz.lower():
            sorunlar.append("açılımı tek satırda, tam olarak şöyle verin: Even More Brilliant than Expected, Right? Beklenenden bile daha parlak, değil mi?")
    return sorunlar


def dosyayi_denetle(yol):
    metin = open(yol, encoding="utf-8").read()
    bloklar = re.split(r"\n\[(\d+)\] KULLANICI: ", metin)[1:]
    toplam = 0
    for no, govde in zip(bloklar[0::2], bloklar[1::2]):
        soru, _, kalan = govde.partition("\nEMBER: ")
        cevap = re.split(r"\n\[istem|\n={10,}", kalan)[0].strip()
        sorunlar = kontrol(cevap)
        toplam += len(sorunlar)
        print(f"[{no}] {soru.strip()[:50]}")
        for s in sorunlar or ["temiz"]:
            print("     -", s)
    print(f"\nToplam sorun: {toplam}")


if __name__ == "__main__":
    dosyayi_denetle(sys.argv[1] if len(sys.argv) > 1 else "test_sonuclari.txt")
