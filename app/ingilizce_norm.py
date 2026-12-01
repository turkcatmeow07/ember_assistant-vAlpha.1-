# -*- coding: utf-8 -*-
import re
from pathlib import Path
from en2tr_phonetic import EnglishNormalizer

K = Path(__file__).parent
D = K / "data"
D.mkdir(exist_ok=True)
DUZ = D / "duzeltmeler.txt"
if not DUZ.exists():
    DUZ.write_text("# kelime = okunuş   (örnek: claude = klod)\n", encoding="utf-8")

_n = EnglishNormalizer(
    turkish_words=D / "tr_50k.txt" if (D / "tr_50k.txt").exists() else None,
    english_words=D / "en_50k.txt" if (D / "en_50k.txt").exists() else None,
    extra_lexicon=DUZ,
    convert_log=K / "cevrilenler.log",
    unknown_log=K / "bilinmeyenler.log",
)

# "E.M.B.E.R." harf harf değil, ad olarak okunsun. Sondaki nokta cümle sonu olarak kalır.
_EMBER_NOKTALI = re.compile(r"\bE\.\s?M\.\s?B\.\s?E\.\s?R(?:\.(?=\s*[,;:)]|\s+(?-i:[a-zçğıöşü])))?", re.I)


# "Tamam, efendim" -> "Tamam efendim": virgül sesi kesiyor, ekranda kalan metne dokunulmaz
_EFENDIM_VIRGUL = re.compile(r",\s*(?=efendim\b)", re.I)
_VIRGUL = re.compile(r",\s")


def ingilizce_duzelt(metin):
    metin = _EMBER_NOKTALI.sub("Ember", metin)
    metin = _EFENDIM_VIRGUL.sub(" ", metin)
    return _n.normalize(metin)


def virgulde_bol(tampon, en_az=18):
    """Akışta ilk cümle uzarsa ilk virgülde bölüp sese erken başlatır: (parça, kalan) ya da None.
    Virgülden sonra 'efendim' geliyorsa bölmez; bölünürse efendim ayrı bir sese düşer ve ses kesilir."""
    for m in _VIRGUL.finditer(tampon):
        if m.start() < en_az:
            continue
        sonra = tampon[m.end():]
        if len(sonra) < 8:
            return None          # efendim mi değil mi henüz belli değil, biraz daha bekle
        if sonra[:7].lower() == "efendim":
            continue
        return tampon[:m.start() + 1], sonra
    return None


# ---- Tamamen İngilizce cümle modu: her kelime fonemle çevrilir (dil tahmini yok)
_EN_KELIME = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")


def _en_kelime(m):
    w = m.group(0)
    low = w.lower().replace("’", "'")
    if low in _n.lex:
        return _n.lex[low]
    if w.isupper() and 2 <= len(w) <= 5 and w in _n.acronyms:
        return _n.spell_letters(w)
    ph_adi = low if low in _n.cmu else low.replace("'", "")
    out = _n.respell(ph_adi)
    return out if out else w


def ingilizce_tam(metin):
    """Cümlenin tamamı İngilizce: lexicon önce, sonra her kelime ARPAbet'ten Türkçe okunuşa."""
    parcalar = _n._PROTECT.split(metin)
    cikti = []
    for i, p in enumerate(parcalar):
        if i % 2:
            cikti.append(p)
        else:
            cikti.append(_EN_KELIME.sub(_en_kelime, _n._fix_numbers(p)))
    return "".join(cikti)
