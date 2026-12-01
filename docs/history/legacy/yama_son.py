# -*- coding: utf-8 -*-
from pathlib import Path


def oku(d):
    return Path(d).read_text(encoding="utf-8")


def yaz(d, t):
    Path(d).write_text(t, encoding="utf-8")


d = "en2tr_phonetic.py"
t = oku(d)
anchor = "        elif b in _SIMPLE_V:\n"
if t.count(anchor) != 1:
    print("[HATA] en2tr_phonetic.py: çapa satırı bulunamadı, dokunmadım.")
else:
    eski_iy = 'elif b == "IY" and s in ("1", "2") and "ee" in letter_of.get(i, ""):'
    if eski_iy in t:
        t = t.replace(eski_iy, 'elif b == "IY" and s in ("1", "2"):')
    kurallar = [
        ('elif b == "IY" and s in ("1", "2"):',
         '        elif b == "IY" and s in ("1", "2"):\n            out.append("ii")                         # meeting, feedback, stream, email, harf adları\n'),
        ("# download -> davnloud",
         '        elif b == "OW" and "oa" in letter_of.get(i, ""):\n            out.append("ou")                         # download -> davnloud\n'),
        ("# Claude -> kloud",
         '        elif b == "AO" and "au" in letter_of.get(i, ""):\n            out.append("ou")                         # Claude -> kloud\n'),
        ("# firmware -> förmveir",
         '        elif b == "EH" and nxt == "R" and letter_of.get(i, "") == "a":\n            out.append("ei")                         # firmware -> förmveir\n'),
        ("# android, amazon -> an, am",
         '        elif b == "AE" and i == 0 and nxt in ("N", "M"):\n            out.append("a")                          # android, amazon -> an, am\n'),
    ]
    for isaret, kod in kurallar:
        if isaret not in t:
            t = t.replace(anchor, kod + anchor)
    degisimler = [
        ('            out.append("ör" if s in ("1", "2") else "ır")\n',
         '            out.append("ör" if s in ("1", "2") else ("or" if letter_of.get(i) == "o" else "ır"))  # error, doctor\n',
         "# error, doctor"),
        ('                out.append("a" if (i == 0 or final_a) else "ı")\n',
         '                out.append(g if (g in ("i", "u") and i != 0) else ("a" if (i == 0 or final_a) else "ı"))  # notification, linux\n',
         "# notification, linux"),
    ]
    for eski, yeni, isaret in degisimler:
        if isaret in t:
            continue
        if t.count(eski) != 1:
            print(f"[HATA] aranan satır bulunamadı: {eski.strip()[:50]}")
        else:
            t = t.replace(eski, yeni)
    yaz(d, t)
    print("[tamam] en2tr_phonetic.py")

d = "test_en2tr.py"
t = oku(d)
for eski, yeni in [
    ('"meeting\'e gel": "miting\'e gel"', '"meeting\'e gel": "miiting\'e gel"'),
    ('"keyboard": "kibord"', '"keyboard": "kiibord"'),
    ('"API GPU TRT TBMM": "ey pi ay ci pi yu TRT TBMM"', '"API GPU TRT TBMM": "ey pii ay cii pii yu TRT TBMM"'),
    ('"OpenAI ve ChatGPT": "opın ey ay ve çet ci pi ti"', '"OpenAI ve ChatGPT": "opın ey ay ve çet cii pii tii"'),
]:
    if eski in t:
        t = t.replace(eski, yeni)
yaz(d, t)
print("[tamam] test_en2tr.py")

d = "ember_sesli.py"
t = oku(d)
if "from ingilizce_norm import ingilizce_duzelt" not in t and t.count("import ember\n") == 1:
    t = t.replace("import ember\n", "import ember\nfrom ingilizce_norm import ingilizce_duzelt\n")
if "metin_q.put(ingilizce_duzelt(parca))" not in t and t.count("        metin_q.put(parca)\n") == 1:
    t = t.replace("        metin_q.put(parca)\n", "        metin_q.put(ingilizce_duzelt(parca))\n")
yaz(d, t)
print("[tamam] ember_sesli.py")
