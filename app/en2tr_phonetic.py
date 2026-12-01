"""
en2tr_phonetic v2 -- Türkçe TTS (EMA Lightning) için İngilizce kelimeleri Türkçe okunuşa çevirir.

Tasarım (neden böyle):
  EMA karakter tabanlı bir Türkçe modeldir; harfleri Türkçe kurallarıyla okur. Yani yapılacak iş
  "İngilizce sesi, Türkçe harflerle, Türkçe okununca en yakın sesi verecek şekilde yazmak"tır.

  1. Telaffuz: CMUdict (ARPAbet fonemleri). Sözlükte yoksa: bileşik kelime bölme -> g2p_en.
  2. Fonem -> Türkçe harf: Türkçenin 8 ünlüsüne ve ünsüz envanterine göre, bağlama duyarlı
     (imla ipucuyla o/a ayrımı, ünlü çarpışmasında y kayması: "tiyatro, diyet" gibi).
  3. Hangi kelime İngilizce?  Elle liste -> zorunlu liste -> dil skoru (TR/EN altyazı frekans
     oranı) -> imla ipuçları. Türkçe çekimli biçimler basit bir kök bulucuyla ayıklanır.
  4. Ek uyumu: 'Python'u' gibi apostrofla gelen ekler, çevrilen kelimenin OKUNUŞUNA göre
     yeniden uyumlanır (ünlü uyumu, d/t, c/ç).
  5. İngilizce sayı biçimi (1,000 / 3.5) Türkçeye çevrilir. Sayı/tarih/para okumasını
     EMA'nın içindeki normalizer-tr yapar; burada tekrarlanmaz.

Kullanım:
    prep = EnglishNormalizer(turkish_words="data/tr_50k.txt", english_words="data/en_50k.txt")
    tts.say(prep.normalize(reply))        # ekrana reply'ı (orijinal) bas
"""
from __future__ import annotations

import math
import re
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

try:
    import cmudict as _cmudict
except ImportError:
    _cmudict = None

LIST_URLS = {
    "tr_50k.txt": "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/tr/tr_50k.txt",
    "en_50k.txt": "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/en/en_50k.txt",
}


def download_lists(dest: str | Path | None = None) -> None:
    """Dil listelerini uygulamanın data/ klasörüne indirir (lisansı kullanmadan önce kontrol et)."""
    dest = Path(dest) if dest is not None else Path(__file__).resolve().parent / "data"
    dest.mkdir(parents=True, exist_ok=True)
    for name, url in LIST_URLS.items():
        urllib.request.urlretrieve(url, dest / name)
        print("indirildi:", dest / name)


# ===========================================================================
# 1) FONEM -> TÜRKÇE HARF
# ===========================================================================
@dataclass
class Style:
    """Türkçede karşılığı olmayan iki sesin seçimi (kulakla karar ver)."""
    theta: str = "t"   # θ (think, Python): "t" (TDK alışkanlığı: triler, payton) veya "s"
    eth: str = "d"     # ð (the, that): "d" veya "z"


_CONS = {
    "B": "b", "CH": "ç", "D": "d", "F": "f", "G": "g", "HH": "h", "JH": "c", "K": "k",
    "L": "l", "M": "m", "N": "n", "P": "p", "R": "r", "S": "s", "SH": "ş", "T": "t",
    "V": "v", "W": "v", "Y": "y", "Z": "z", "ZH": "j",
}
_VOWELS_ARPA = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"}
_SIMPLE_V = {
    "AE": "e",    # trap: Türkçe /e/ kapalı hecede zaten [æ]'ya yakın (gel, ben)
    "AO": "o", "AW": "av", "AY": "ay", "EH": "e", "EY": "ey", "IH": "i", "IY": "i",
    "OW": "o", "OY": "oy", "UH": "u", "UW": "u",
}

# İngilizce harf adları (kısaltmalar için), aynı fonem tablosundan üretilir.
_LETTER_PHONES = {
    "A": "EY1", "B": "B IY1", "C": "S IY1", "D": "D IY1", "E": "IY1", "F": "EH1 F",
    "G": "JH IY1", "H": "EY1 CH", "I": "AY1", "J": "JH EY1", "K": "K EY1", "L": "EH1 L",
    "M": "EH1 M", "N": "EH1 N", "O": "OW1", "P": "P IY1", "Q": "K Y UW1", "R": "AA1 R",
    "S": "EH1 S", "T": "T IY1", "U": "Y UW1", "V": "V IY1", "W": "D AH1 B AH0 L Y UW0",
    "X": "EH1 K S", "Y": "W AY1", "Z": "Z IY1",
}


def _vowel_groups(word: str, n_vowels: int) -> list[str] | None:
    """İmladaki ünlü harf gruplarını fonem ünlüleriyle hizala (sessiz sondaki e düşebilir)."""
    w = re.sub(r"[^a-z]", "", word.lower())

    def groups(s: str) -> list[str]:
        s = re.sub(r"^y(?=[aeiou])", "", s)
        return re.findall(r"[aeiouy]+", s)

    cands = []
    if len(w) > 2 and w.endswith("e") and w[-2] not in "aeiouy":
        cands.append(groups(w[:-1]))
    cands.append(groups(w))
    for g in cands:
        if len(g) == n_vowels:
            return g
    return None


def arpabet_to_turkish(phones: list[str], word: str | None = None, style: Style | None = None) -> str:
    style = style or Style()
    ph = [(p.rstrip("012"), p[-1] if p[-1] in "012" else "") for p in phones]
    n = len(ph)
    vpos = [i for i, (b, _) in enumerate(ph) if b in _VOWELS_ARPA]
    groups = _vowel_groups(word, len(vpos)) if word else None
    letter_of = {pos: groups[k] for k, pos in enumerate(vpos)} if groups else {}
    out: list[str] = []
    for i, (b, s) in enumerate(ph):
        prev = ph[i - 1][0] if i else None
        nxt = ph[i + 1][0] if i + 1 < n else None
        if b in _CONS:
            out.append(_CONS[b])
        elif b == "TH":
            out.append(style.theta)
        elif b == "DH":
            out.append(style.eth)
        elif b == "NG":
            # [ŋ]: Türkçede "n" k/g'den önce zaten [ŋ] olur; diğer yerde "ng"
            out.append("n" if nxt in ("K", "G") else "ng")
        elif b == "AA":
            g = letter_of.get(i)
            if g is not None:
                o = ("o" in g and "a" not in g) or prev == "W"
            else:
                w = (word or "").lower()
                o = ("o" in w and "a" not in w) or prev == "W"
            out.append("o" if o else "a")
        elif b == "AH":
            if s in ("1", "2"):
                out.append("a")                       # strut: "cut" -> kat
            else:                                     # schwa: Türkçede ünlü azalması yok
                g = letter_of.get(i, "")
                w = (word or "").lower()
                final_a = i == n - 1 and (g.startswith("a") or (not g and w.endswith("a")))
                out.append(g if (g in ("i", "u") and i != 0) else ("a" if (i == 0 or final_a) else "ı"))  # notification, linux
        elif b == "ER":
            out.append("ör" if s in ("1", "2") else ("or" if letter_of.get(i) == "o" else "ır"))  # error, doctor
        elif b in ("IY", "IH") and nxt in _VOWELS_ARPA:
            out.append("iy")                          # ünlü çarpışması: tiyatro, diyet, aydiya
        elif b == "IY" and s in ("1", "2"):
            out.append("ii")                         # meeting, feedback, stream, email, harf adları
        elif b == "OW" and "oa" in letter_of.get(i, ""):
            out.append("ou")                         # download -> davnloud
        elif b == "AO" and "au" in letter_of.get(i, ""):
            out.append("ou")                         # Claude -> kloud
        elif b == "EH" and nxt == "R" and letter_of.get(i, "") == "a":
            out.append("ei")                         # firmware -> förmveir
        elif b == "AE" and i == 0 and nxt in ("N", "M"):
            out.append("a")                          # android, amazon -> an, am
        elif b in _SIMPLE_V:
            out.append(_SIMPLE_V[b])
    return "".join(out)


# ===========================================================================
# 2) DİL SKORU, TÜRKÇE KÖK BULUCU, İMLA İPUÇLARI
# ===========================================================================
_EN_CUES = re.compile(r"[wxq]|th|sh|ck|ph|wh|ght|ough|tion|ee|oo|ou|ea|oa|ing$|ly$")

# Kelime listesi yokken, yaygın ve CMUdict'le çakışabilen kısa Türkçe kelimeler
_TR_BLOCK = set("ama ben bir bu da de en her ile ne var yok ya kar kal sen ten al at an can man sin bin dam ev el ek ay ali ata ela dan den ki ve ise".split())

_TR_SUFFIXES = sorted("""
lar ler in un nin nun leri lari lerin larin ler lere lara lerde larda lerden lardan
i u e a de da te ta den dan ten tan le la ye ya yi yu im um iz uz si su ci cu li lu
lik luk dir dur tir tur mis siz suz ce ca ki ken ten
""".split(), key=len, reverse=True)
_SOFT = {"b": "p", "c": "ç", "d": "t", "g": "k"}


class _Freq:
    def __init__(self, src: str | Path | Iterable[str]):
        self.c: dict[str, int] = {}
        if isinstance(src, (str, Path)):
            lines = Path(src).read_text(encoding="utf-8").splitlines()
        else:
            lines = list(src)
        for ln in lines:
            a = ln.split()
            if not a:
                continue
            self.c[a[0].lower()] = int(a[1]) if len(a) > 1 and a[1].isdigit() else 1
        self.total = sum(self.c.values()) or 1

    def p(self, w: str) -> float | None:
        n = self.c.get(w)
        return None if n is None else n / self.total

    def floor(self) -> float:
        return 0.5 / self.total


class _Lang:
    """İngilizce/Türkçe kelime frekans oranı + Türkçe kök bulucu."""

    def __init__(self, tr: _Freq | None, en: _Freq | None):
        self.tr, self.en = tr, en

    def score(self, w: str) -> float | None:
        """log(p_en/p_tr). Pozitif: İngilizce, negatif: Türkçe. Hiçbir listede yoksa None."""
        if not (self.tr and self.en):
            return None
        a, b = self.en.p(w), self.tr.p(w)
        if a is None and b is None:
            return None
        return math.log((a or self.en.floor()) / (b or self.tr.floor()))

    def tr_stem(self, w: str, depth: int = 3) -> bool:
        """w, Türkçe listedeki bir kelimenin çekimli biçimi mi? (adresinde -> adres)"""
        if not self.tr or depth == 0:
            return False
        for suf in _TR_SUFFIXES:
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                stem = w[: -len(suf)]
                cands = [stem] + ([stem[:-1] + _SOFT[stem[-1]]] if stem[-1] in _SOFT else [])
                if any(c in self.tr.c for c in cands) or self.tr_stem(stem, depth - 1):
                    return True
        return False


def _harmony_violated(w: str) -> bool:
    vs = [c for c in w if c in "aeiou"]
    return len(vs) >= 2 and any(c in "aou" for c in vs) and any(c in "ei" for c in vs)


# ===========================================================================
# 3) EK UYUMU ('Python'u, 'meeting'e, 'Groq'ta)
# ===========================================================================
_TR_V = set("aeıioöuü")
_BACKV = set("aıou")
_I4 = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}


def harmonize_suffix(root: str, suf: str) -> str:
    """Çevrilen kökün OKUNUŞUNA göre eki uyumla. Emin değilse eki olduğu gibi bırak."""
    if not suf or any(c in suf for c in "oö") or not root:
        return suf
    last = next((c for c in reversed(root) if c in _TR_V), None)
    if last is None:
        return suf
    if root.endswith("l") and last in "aou":      # ön ünlülü l istisnaları (gol'ü) sözcüğe bağlı
        return suf
    if root[-1] not in _TR_V and re.match(r"y[aeıiuü]", suf):
        suf = suf[1:]                              # tampon y yalnızca ünlüden sonra: ay'a, vayfay'a
    s = list(suf)
    voiceless = root[-1] in "çfhkpsşt"
    if len(s) > 1 and s[0] in "dt" and s[1] in "aeıiuü":
        s[0] = "t" if voiceless else "d"
    elif len(s) > 1 and s[0] in "cç" and s[1] in "aeıiuü":
        s[0] = "ç" if voiceless else "c"
    prev = last
    for i, ch in enumerate(s):
        if ch in "ae":
            s[i] = ch = "a" if prev in _BACKV else "e"
        elif ch in "ıiuü":
            s[i] = ch = _I4[prev]
        if ch in _TR_V:
            prev = ch
    if suf.endswith("ki"):                        # -ki uyuma girmez
        s[-2:] = list("ki")
    return "".join(s)


# ===========================================================================
# 4) ANA SINIF
# ===========================================================================
# Fonemle üretilmesi riskli/yanlış olan birkaç marka. Gerisi fonemden gelir.
DEFAULT_LEXICON = """
WhatsApp = vatsap
PyTorch = paytorç
Groq = grok
Xiaomi = şaomi
Huawei = huavey
Gmail = cimeyl
NVIDIA = envidya
OK = okey
Okay = okey
"""

# Asistanın ve modelin adı: her yazımda (Ember/EMBER/ember, EMA/Ema) aynı okunuş. names= ile ekleme yapabilirsin.
DEFAULT_NAMES = {"Ember": "embır", "EMA": "ema"}

# Bu kelimeler yazıldığı gibi geçerse her zaman fonemle çevrilir (dil skoru atlanır).
DEFAULT_FORCE_ENGLISH = set("""
app email password login backup shift enter online offline update download meeting
deadline reminder timer notification weekend selfie podcast playlist stream live story
like follow share screenshot smartphone keyboard firmware software hardware laptop router
token chat prompt feedback file link click cloud server error
claude android apple amazon gemini nike microsoft windows linux excel slack zoom teams steam
twitter starbucks netflix spotify discord reddit chrome notion whisper python google anthropic
""".split())

# İngilizce harf harf okunan kısaltmalar. Türkçe kısaltmalara (TRT, TBMM, KDV) dokunulmaz.
DEFAULT_ACRONYMS = set("""
API GPT GPU CPU USB PDF SSD HDD TTS STT ASR LLM AI SQL HTML CSS JSON URL PC RAM ROM CEO FAQ
VPN DNS SMS HDMI QR IT UI UX
""".split())


class EnglishNormalizer:
    def __init__(
        self,
        turkish_words: str | Path | Iterable[str] | None = None,
        english_words: str | Path | Iterable[str] | None = None,
        extra_lexicon: str | Path | None = None,
        extra_force_english: str | Path | Iterable[str] | None = None,
        extra_acronyms: Iterable[str] = (),
        keep_words: Iterable[str] = (),
        names: dict[str, str] | None = None,
        unknown_log: str | Path | None = None,
        convert_log: str | Path | None = None,
        style: Style | None = None,
        threshold: float = 5.0,
        use_g2p: bool = True,
        fix_number_format: bool = True,
    ) -> None:
        self.cmu = _cmudict.dict() if _cmudict else {}
        self.style = style or Style()
        self.thr = threshold
        self.lex: dict[str, str] = {}
        self._load_lex(DEFAULT_LEXICON)
        for k, v in {**DEFAULT_NAMES, **(names or {})}.items():                # özel isimler: her yazımda (Ember/EMBER/ember) aynı okunuş
            self.lex[k.lower()] = v
        if extra_lexicon:
            self._load_lex(Path(extra_lexicon).read_text(encoding="utf-8"))
        self.force = set(DEFAULT_FORCE_ENGLISH) | self._words(extra_force_english)
        self.acronyms = set(DEFAULT_ACRONYMS) | set(extra_acronyms)
        self.keep = {w.lower() for w in keep_words}      # asla çevrilmeyecek kelimeler (ör. Ember)
        tr = _Freq(turkish_words) if turkish_words else None
        en = _Freq(english_words) if english_words else None
        self.lang = _Lang(tr, en)
        self.unknown_log = Path(unknown_log) if unknown_log else None
        self.convert_log = Path(convert_log) if convert_log else None
        self._seen: set[str] = set()
        self.use_g2p, self._g2p, self._g2p_failed = use_g2p, None, False
        self.fix_number_format = fix_number_format

    # -- yükleme ------------------------------------------------------------
    def _load_lex(self, text: str) -> None:
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = (s.strip() for s in line.split("=", 1))
                self.lex[k.lower()] = v

    @staticmethod
    def _words(src) -> set[str]:
        if not src:
            return set()
        if isinstance(src, (str, Path)):
            return {l.split()[0].lower() for l in Path(src).read_text(encoding="utf-8").splitlines() if l.split()}
        return {w.lower() for w in src}

    # -- telaffuz -------------------------------------------------------------
    def phones(self, w: str) -> list[str] | None:
        """ARPAbet: CMUdict -> bileşik kelime bölme -> g2p_en."""
        prons = self.cmu.get(w)
        if prons:
            return prons[0]
        best = None
        for i in range(3, len(w) - 2):
            a, b = self.cmu.get(w[:i]), self.cmu.get(w[i:])
            if a and b and (best is None or min(i, len(w) - i) > best[0]):
                best = (min(i, len(w) - i), a[0] + b[0])
        if best:
            return best[1]
        if self.use_g2p and not self._g2p_failed:
            try:
                if self._g2p is None:
                    from g2p_en import G2p
                    self._g2p = G2p()
                ph = [p for p in self._g2p(w) if re.fullmatch(r"[A-Z]{1,2}[012]?", p)]
                return ph or None
            except Exception:
                self._g2p_failed = True
        return None

    def respell(self, w: str) -> str | None:
        # Marka/özel kelime sözlüğü, fonem sözlüğünde bulunmayan adları da kapsar.
        if w.lower() in self.lex:
            return self.lex[w.lower()]
        ph = self.phones(w.lower())
        return arpabet_to_turkish(ph, w, self.style) if ph else None

    def spell_letters(self, acr: str) -> str:
        return " ".join(arpabet_to_turkish(_LETTER_PHONES[c].split(), None, self.style) for c in acr.upper() if c in _LETTER_PHONES)

    # -- karar: bu kelime İngilizce mi? -------------------------------------
    def is_english(self, w: str, strict: bool = False) -> tuple[bool, str]:
        if w in self.force:
            return True, "force"
        if len(w) < 4:
            return False, ""
        in_cmu = w in self.cmu
        cue = bool(_EN_CUES.search(w))
        s = self.lang.score(w)
        have_lists = self.lang.tr is not None and self.lang.en is not None
        if have_lists:
            if s is not None:
                if s >= self.thr:
                    return True, f"freq {s:.1f}"
                return (cue and s > -2.0), (f"cue (skor {s:.1f})" if cue else "")
            if self.lang.tr_stem(w):                 # listede yok ama Türkçe kökü var
                return False, ""
            if cue:
                return True, "cue"
            if in_cmu and not strict and _harmony_violated(w):
                self._log(self.unknown_log, w)       # adaylar: otomatik çevirme, sen karar ver
            return False, ""
        # liste yok: yalnızca güçlü ipucu (uyum sezgisi Türkçeyi bozar: yani, anne, haber)
        if w in _TR_BLOCK:
            return False, ""
        return cue, "cue"

    def _convert_word(self, w: str, strict: bool = False) -> tuple[str | None, str]:
        low = w.lower()
        if low in self.keep:
            return None, ""
        if low in self.lex:
            return self.lex[low], "sözlük"
        ok, why = self.is_english(low, strict)
        if not ok:
            return None, ""
        if low not in self.cmu and low not in self.force and not _EN_CUES.search(low):
            return None, ""                          # CMUdict'te yok ve ipucu yok: dokunma
        out = self.respell(low)
        if out is None:
            self._log(self.unknown_log, low)
            return None, ""
        return out, why

    def _log(self, path: Path | None, line: str) -> None:
        if path and line not in self._seen:
            self._seen.add(line)
            with path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")

    # -- jeton: Groq, YouTube, API, Wi-Fi, GPT-4o -----------------------------
    _CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")

    def _convert_part(self, part: str, strict: bool, in_camel: bool) -> str | None:
        if part.isdigit():
            return part
        if part.isupper() and 2 <= len(part) <= 5 and (part in self.acronyms or in_camel):
            return self.spell_letters(part)
        if in_camel and len(part) == 1 and part.islower():
            return self.spell_letters(part)          # iPhone, eBay: i -> ay, e -> i
        out, why = self._convert_word(part, strict)
        if out is None and in_camel and part.lower() not in self.lex:
            # camelCase parçası güçlü marka kanıtıdır: listeye bakmadan fonemle
            if part.lower() in self.cmu or _EN_CUES.search(part.lower()):
                out = self.respell(part)
        return out

    def _convert_token(self, tok: str, strict: bool) -> str | None:
        low = tok.lower()
        if low in self.keep:
            return None
        if low in self.lex:
            return self.lex[low]
        joined = low.replace("-", "")
        if "-" in tok and joined in self.cmu:        # Wi-Fi, e-mail
            return self.respell(joined)
        pieces = tok.split("-")
        outs, changed = [], False
        for piece in pieces:
            conv = self._convert_piece(piece, strict)
            changed |= conv is not None
            outs.append(conv if conv is not None else piece)
        return " ".join(outs) if changed else None

    def _convert_piece(self, piece: str, strict: bool) -> str | None:
        if piece.lower() in self.lex:
            return self.lex[piece.lower()]
        runs = re.findall(r"[A-Za-z]+|\d+", piece)
        if len(runs) > 1:                            # gpt4 -> gpt + 4
            outs = [self._convert_piece(r, strict) if not r.isdigit() else r for r in runs]
            if all(o is None or o == r for o, r in zip(outs, runs)):
                return None
            return " ".join(o if o is not None else r for o, r in zip(outs, runs))
        if piece.isupper() and 2 <= len(piece) <= 5:
            return self.spell_letters(piece) if piece in self.acronyms else None
        parts = [p for p in self._CAMEL.split(piece) if p]
        if len(parts) > 1:                           # YouTube, iPhone, OpenAI, macOS
            outs = [self._convert_part(p, strict, True) for p in parts]
            if any(o is None for o in outs):
                return None
            multi = any(" " in o for o in outs)
            return (" " if multi else "").join(outs)
        return self._convert_part(piece, strict, False)

    # -- sayı biçimi -----------------------------------------------------------
    _EN_THOUSANDS = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?!\d|,\d)")
    _DEC_DOT = re.compile(r"(?<![\d.,:])(\d+)\.(\d{1,2})(?![\d.]|\.\d)(?!['’])")
    _UNIT_AFTER = re.compile(r"\s?(?:%|°|kg|g|km|m|cm|mm|ml|l|ms|sn|dk|TL|USD|EUR)\b", re.I)
    _VERSION_PRE = ("v", "versiyon", "sürüm", "version", "python", "ios", "android", "windows")

    def _fix_numbers(self, text: str) -> str:
        def thousands(m: re.Match) -> str:
            whole, _, frac = m.group(0).partition(".")
            return whole.replace(",", "") + ("," + frac if frac else "")

        def decimal(m: re.Match) -> str:
            a, b = m.group(1), m.group(2)
            pw = re.findall(r"([^\W\d_]+)\s*$", text[:m.start()])
            if pw and pw[0].lower() in self._VERSION_PRE:
                return m.group(0)                    # sürüm 3.5: nokta kalsın
            if len(b) == 2 and not self._UNIT_AFTER.match(text, m.end()) \
                    and text[m.start() - 1:m.start()] not in ("%", "$", "€", "£", "¥", "₺"):
                return m.group(0)                    # 14.30 / 10.15: saat mi sürüm mü belirsiz
            return f"{a},{b}"

        # "1.000" belirsiz: Türkçe binlik varsay, dokunma
        return self._DEC_DOT.sub(decimal, self._EN_THOUSANDS.sub(thousands, text))

    # -- ana giriş -------------------------------------------------------------
    _PROTECT = re.compile(r"(\S+@\S+|https?://\S+|www\.\S+|\b[\w-]+\.(?:com|net|org|io|dev|ai|tr)\b\S*)")
    _TOKEN = re.compile(
        r"(?<![^\W_])([A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)(?![^\W_])(?:(['’])([^\W\d_]+))?"
    )

    def _convert_segment(self, seg: str) -> str:
        def repl(m: re.Match) -> str:
            tok, apos, suffix = m.group(1), m.group(2), m.group(3)
            before = seg[:m.start()].rstrip()
            sentence_start = not before or before[-1] in ".!?:\n"
            strict = tok[0].isupper() and not sentence_start and not tok.isupper() \
                and not self._CAMEL.search(tok) and tok.lower() not in self.force
            conv = self._convert_token(tok, strict)
            if conv is None:
                return m.group(0)
            self._log(self.convert_log, f"{tok}\t{conv}")
            if apos:
                return conv + "'" + harmonize_suffix(conv.split(" ")[-1], suffix)
            return conv
        return self._TOKEN.sub(repl, seg)

    def normalize(self, text: str) -> str:
        pieces = self._PROTECT.split(text)
        out = []
        for i, p in enumerate(pieces):
            if i % 2:
                out.append(p)
            else:
                if self.fix_number_format:
                    p = self._fix_numbers(p)
                out.append(self._convert_segment(p))
        return "".join(out)

    def explain(self, word: str) -> str:
        ph = self.phones(word.lower())
        ok, why = self.is_english(word.lower())
        return (f"{word}: ARPAbet={' '.join(ph) if ph else '-'} -> {self.respell(word) or '-'} | "
                f"otomatik dönüşür mü: {ok} ({why or 'hayır'}) | skor={self.lang.score(word.lower())}")


def main(argv: list[str]) -> None:
    if argv[:1] == ["--download-lists"]:
        return download_lists(argv[1] if len(argv) > 1 else None)
    d = Path(__file__).resolve().parent / "data"
    n = EnglishNormalizer(
        turkish_words=d / "tr_50k.txt" if (d / "tr_50k.txt").exists() else None,
        english_words=d / "en_50k.txt" if (d / "en_50k.txt").exists() else None,
    )
    if argv[:1] == ["--explain"]:
        for w in argv[1:]:
            print(n.explain(w))
    else:
        print(n.normalize(" ".join(argv)) if argv else "kullanım: python en2tr_phonetic.py 'metin' | --explain kelime | --download-lists")


if __name__ == "__main__":
    main(sys.argv[1:])
