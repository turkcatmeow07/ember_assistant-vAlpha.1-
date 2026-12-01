# -*- coding: utf-8 -*-
"""EMBER ortak kişisel hafıza: açık notlar ve isteğe bağlı ilişki grafiği araması.

Bu hafıza PROJE KLASÖRÜNÜN DIŞINDA durur: EMBER klasörünü silip yeniden indirsen de notların gitmez.
PC ve telefon aynı sunucuya bağlandığı için aynı hafızaya yazar/okur ("ortak").

Konum (öncelik sırası):
  1. ortam değişkeni EMBER_HAFIZA_DIZINI
  2. app/data/hafiza_konumu.json  ->  {"dizin": "D:\\EMBER_Hafiza"}
  3. varsayılan: <kullanıcı klasörü>/EMBER_Hafiza   (Windows'ta C:\\Users\\<ad>\\EMBER_Hafiza)
Proje klasörünün içindeki bir konum reddedilir (silinince hafıza da giderdi).

Dosya düzeni:
  notlar.jsonl   her satır bir kayıt; yalnızca eklenir. Silme, "sil" işaretli yeni satırdır (veri kaybı olmasın).

Güvenlik: Yazma yalnızca kullanıcının açık "not al/hatırla" komutuyla yapılır. Modelin tek izni,
hafıza ile ilgili açık isteklerde gösterilen salt-okunur arama aracıdır. Arama bütün notları isteme
eklemez; doğrudan eşleşmeleri ve ortak kavramlardan bağlı notları sınırlı sayıda döndürür.
"""
import json
import math
import os
import re
from collections import Counter, defaultdict
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

APP = Path(__file__).resolve().parent
PROJE = APP.parent
MAX_NOT = 2000
_KILIT = threading.Lock()
_HASSAS_DESENLER = (
    re.compile(r"(?i)\b(?:şifre\w*|parola\w*|password\w*|api[ _-]?key|api anahtarı|access[ _-]?token|bearer)\b\s*[:=]?\s*\S+"),
    re.compile(r"(?i)\b(?:iban|banka kartı|kredi kartı|kart numarası|banka hesap numarası|hesap no|cvv|cvc)\b.{0,24}\b(?:tr\d{2})?(?:[\d ]{3,30})"),
    re.compile(r"(?i)\b(?:tckn|tc kimlik|kimlik numarası|tam adım|doğum tarihi|ikamet adresim|ev adresim)\b.{0,16}(?:\d{6,}|\S{3,})"),
    re.compile(r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b"),
    re.compile(r"(?<!\d)(?:\+?90[\s-]?)?0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)"),
)
_DURAK = set("acaba ama ancak artik aslinda az bazi belki ben beni benim beri bes bile bir bircok biri birkaç biz bize bu bunu bunun da daha de deki defa diye dort dokuz en etti gibi gore hangi hem hep hepsi her hic iki ile ise kez ki kim kimi kimse kisa mi mu mü ne neden nerede nereye niye o olan olarak oldu olmak onlar onlara onu onun orada ise sanki sekiz sen seni sizin siz su ta tabi tam tum uc ve veya ya yani yedi yine yok cok".split())


class HafizaHatasi(Exception):
    pass


def _icinde_mi(yol: Path, kok: Path) -> bool:
    try:
        yol.relative_to(kok)
        return True
    except ValueError:
        return False


def hafiza_dizini() -> Path:
    ham = os.environ.get("EMBER_HAFIZA_DIZINI", "").strip()
    if not ham:
        try:
            ham = str(json.loads((APP / "data" / "hafiza_konumu.json").read_text(encoding="utf-8")).get("dizin", "")).strip()
        except (OSError, ValueError, AttributeError):
            ham = ""
    yol = Path(ham).expanduser() if ham else Path.home() / "EMBER_Hafiza"
    yol = yol.resolve()
    if _icinde_mi(yol, PROJE.resolve()):
        raise HafizaHatasi("Hafıza klasörü EMBER proje klasörünün içinde olamaz; proje silinirse hafıza da giderdi.")
    return yol


def _dosya() -> Path:
    d = hafiza_dizini()
    d.mkdir(parents=True, exist_ok=True)
    return d / "notlar.jsonl"


def _kucuk(s: str) -> str:
    """Türkçe büyük/küçük harf farkını kaldırır (İ/I sorunu) ve aksan farkını korur."""
    return s.replace("İ", "i").replace("I", "ı").lower()


def _oku() -> list:
    """Silinmemiş notlar, eskiden yeniye. Bozuk satırlar atlanır, dosya asla değiştirilmez."""
    yol = _dosya()
    if not yol.exists():
        return []
    notlar, silinen = {}, set()
    for satir in yol.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            k = json.loads(satir)
            if not isinstance(k, dict) or "id" not in k:
                continue
        except ValueError:
            continue
        if k.get("sil"):
            silinen.add(k["id"])
        elif isinstance(k.get("metin"), str):
            notlar[k["id"]] = k
    return [n for i, n in notlar.items() if i not in silinen]


def _ekle_satir(kayit: dict):
    yol = _dosya()
    with _KILIT, open(yol, "a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def not_ekle(metin: str, kaynak: str = "elle") -> dict:
    metin = " ".join(str(metin).split())[:MAX_NOT]
    if not metin:
        raise HafizaHatasi("Boş not eklenmez.")
    if any(pattern.search(metin) for pattern in _HASSAS_DESENLER):
        raise HafizaHatasi("Şifre, API anahtarı, kart/IBAN veya kimlik numarası hafızaya yazılamaz.")
    kayit = {"id": uuid.uuid4().hex[:6], "t": datetime.now().astimezone().isoformat(timespec="seconds"),
             "metin": metin, "kaynak": kaynak}
    _ekle_satir(kayit)
    return kayit


def not_sil(kimlik: str) -> bool:
    if not any(n["id"] == kimlik for n in _oku()):
        return False
    _ekle_satir({"id": kimlik, "sil": True, "t": datetime.now().astimezone().isoformat(timespec="seconds")})
    return True


def not_guncelle(kimlik: str, yeni_metin: str, kaynak: str = "duzeltme") -> dict | None:
    """Düzeltmeyi yeni sürüm olarak ekler, önceki kimliği tombstone ile devre dışı bırakır."""
    if not any(n["id"] == kimlik for n in _oku()):
        return None
    yeni = not_ekle(yeni_metin, kaynak)
    _ekle_satir({"id": kimlik, "sil": True, "t": datetime.now().astimezone().isoformat(timespec="seconds")})
    return yeni


def son_notlar(adet: int = 10) -> list:
    return _oku()[-adet:][::-1]


def not_ara(sorgu: str, adet: int = 10) -> list:
    kelimeler = [k for k in re.findall(r"\w+", _kucuk(sorgu)) if len(k) > 1]
    if not kelimeler:
        return []
    puanli = []
    for n in _oku():
        govde = _kucuk(n["metin"])
        puan = sum(1 for k in kelimeler if k in govde)
        if puan:
            puanli.append((puan, n["t"], n))
    puanli.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [n for _, _, n in puanli[:adet]]


def _terimler(metin: str) -> set[str]:
    return {kelime for kelime in re.findall(r"[\wçğıöşüâîû]+", _kucuk(str(metin)))
            if len(kelime) > 1 and kelime not in _DURAK}


def graf_ara(sorgu: str, adet: int = 5, *, kayitlar: list[dict] | None = None) -> list[dict]:
    """Not düğümleri ile ayırt edici kavram düğümlerinden doğrudan/ilişkili sonuç bulur.

    Vektör modeli veya eklenti kurmaz. En çok 2.000 kısa not için kavram komşuluğunu
    arama anında kurar; böylece 4 GB RAM'li makinede sürekli arka plan modeli gerekmez.
    """
    sorgu = " ".join(str(sorgu or "").split())[:300]
    terimler = _terimler(sorgu)
    if not terimler:
        return []
    adet = max(1, min(int(adet), 5))
    kaynak = _oku() if kayitlar is None else kayitlar
    notlar = [n for n in kaynak if isinstance(n, dict) and isinstance(n.get("metin"), str)
              and not any(pattern.search(str(n.get("metin", ""))) for pattern in _HASSAS_DESENLER)]
    if not notlar:
        return []
    not_terimleri = {n["id"]: _terimler(n.get("metin", "")) for n in notlar}
    terim_notlari: dict[str, list[str]] = defaultdict(list)
    for n in notlar:
        for terim in not_terimleri[n["id"]]:
            terim_notlari[terim].append(n["id"])
    toplam = len(notlar)
    idf = {t: math.log(1 + toplam / (1 + len(ids))) + 1 for t, ids in terim_notlari.items()}
    dogrudan = {}
    for n in notlar:
        eslesen = terimler & not_terimleri[n["id"]]
        if eslesen:
            dogrudan[n["id"]] = sum(idf.get(t, 1) for t in eslesen)
    if not dogrudan:
        return []

    # Doğrudan eşleşen notlardaki nadir kavramlar, graph komşusu notlara ikinci bir yol açar.
    kavram_puani: Counter[str] = Counter()
    for n in notlar:
        temel = dogrudan.get(n["id"], 0)
        if not temel:
            continue
        kavramlar = not_terimleri[n["id"]] - terimler
        for kavram in kavramlar:
            kavram_puani[kavram] += temel * idf.get(kavram, 1) / max(1, len(kavramlar))
    adaylar = []
    for n in notlar:
        kimlik = n["id"]
        direct = dogrudan.get(kimlik, 0)
        bagli = [t for t in not_terimleri[kimlik] - terimler if kavram_puani.get(t, 0) > 0]
        related = sum(kavram_puani[t] * idf.get(t, 1) for t in bagli) if not direct else 0
        if direct or related:
            adaylar.append((direct, related, n, sorted(bagli, key=lambda t: kavram_puani[t], reverse=True)[:3]))
    adaylar.sort(key=lambda item: (item[0] > 0, item[0] + item[1] * 0.2, item[2].get("t", "")), reverse=True)
    sonuc = []
    for direct, related, note, concepts in adaylar[:adet]:
        sonuc.append({"id": note["id"], "t": note.get("t", ""), "metin": note["metin"],
                      "eslesme": "doğrudan" if direct else "ilişkili",
                      "kavramlar": concepts[:2]})
    return sonuc


def _satir(n: dict) -> str:
    try:
        zaman = datetime.fromisoformat(n["t"]).strftime("%d.%m %H:%M")
    except (ValueError, KeyError):
        zaman = "?"
    return f"[{n['id']}] {zaman} · {n['metin']}"


_AYRAC = r"\s*[:,\-–]?\s*"
_EKLE = re.compile(r"^(?:şunu |bunu )?(?:not al|not et|notla|not yaz)\b" + _AYRAC + r"(.+)$|^(?:şunu |bunu )hatırla\b" + _AYRAC + r"(.+)$|^hatırla\s*:\s*(.+)$", re.I | re.S)
_LISTE = re.compile(r"^(?:son )?notlarım(?:ı)?(?: (?:göster|listele|oku|neler|ne))?\s*\??$|^notlarımı (?:göster|listele|oku)$|^son notlar$", re.I)
_ARA = re.compile(r"^not(?:larımda|larda|lar)? ara(?:ma)?\b" + _AYRAC + r"(.+)$|^(.+?) (?:notlarımda|notlarda) ara$", re.I | re.S)
_SON_SIL = re.compile(r"^son notu sil\s*\.?$", re.I)
_ID_SIL = re.compile(r"^not sil\b\s*[:,\-–]?\s*([0-9a-f]{6})\s*\.?$", re.I)
_ID_DUZELT = re.compile(r"^not (?:düzelt|duzelt|güncelle|guncelle)\b\s*[:,\-–]?\s*([0-9a-f]{6})\s*[:,\-–]?\s*(.+)$", re.I | re.S)
_KONUM = re.compile(r"^hafıza(?:n| )?(?:nerede|konumu|klasörü)\s*\??$", re.I)


def komut_isle(mesaj: str, kaynak: str = "elle"):
    """Mesaj bir hafıza komutuysa çalıştırır ve kullanıcıya gösterilecek cevabı döndürür; değilse None."""
    m = (mesaj or "").strip()
    if not m or len(m) > MAX_NOT + 80:
        return None
    try:
        e = _EKLE.match(m)
        if e:
            metin = next(g for g in e.groups() if g)
            k = not_ekle(metin, kaynak)
            return f"Not alındı. ({k['id']})"
        if _LISTE.match(m):
            liste = son_notlar()
            return "Henüz notun yok." if not liste else "Son notların:\n" + "\n".join(_satir(n) for n in liste)
        a = _ARA.match(m)
        if a:
            sorgu = next(g for g in a.groups() if g)
            bulunan = not_ara(sorgu)
            return f"'{sorgu.strip()}' için not bulunamadı." if not bulunan else "Bulunan notlar:\n" + "\n".join(_satir(n) for n in bulunan)
        if _SON_SIL.match(m):
            liste = son_notlar(1)
            if not liste:
                return "Silinecek not yok."
            not_sil(liste[0]["id"])
            return f"Son not silindi: {liste[0]['metin']}"
        i = _ID_SIL.match(m)
        if i:
            return "Not silindi." if not_sil(i.group(1).lower()) else "Bu numarada not bulamadım."
        d = _ID_DUZELT.match(m)
        if d:
            yeni = not_guncelle(d.group(1).lower(), d.group(2), kaynak)
            return "Not düzeltildi. Yeni numarası: " + yeni["id"] if yeni else "Bu numarada not bulamadım."
        if _KONUM.match(m):
            return f"Hafıza klasörü: {hafiza_dizini()}"
    except HafizaHatasi as e:
        return f"Hafıza hatası: {e}"
    except OSError as e:
        return f"Hafıza klasörüne yazılamadı ({type(e).__name__}). Klasör izinlerini ve konumu kontrol et."
    return None
