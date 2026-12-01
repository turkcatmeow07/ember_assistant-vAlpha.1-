# -*- coding: utf-8 -*-
"""
EMBER hakemi (judge): bir isteğin ne kadar büyük olduğuna ve kaç agent gerektirdiğine karar verir.

Bu modül iş yapmaz, model çağırmaz, ağa çıkmaz ve yetki vermez. Yalnızca "bu istek tek başına mı
cevaplanmalı, bir uzman mı çalışmalı, birkaç işçi paralel mi gitmeli, yoksa planlı orkestra mı gerekir?"
sorusuna kural tabanlı, açıklanabilir ve ücretsiz bir cevap üretir. Kararı uygulayacak katman (Şef) ve
izin kapısı ayrıdır; hakemin kararı hiçbir araç, onay veya ücret izni anlamına gelmez.

Seviyeler (küçükten büyüğe):
  dogrudan   Ember kendisi cevaplar; agent çağrılmaz (sohbet, kısa soru, duygusal konuşma).
  uzman      Tek bir uzman agent çalışır (tek odaklı kod/analiz/yazım işi).
  paralel    2-3 bağımsız işçi aynı anda çalışır, sonuçlar birleştirilir.
  orkestra   Planla -> paralel işçiler -> eleştirmen -> birleştir (çok adımlı büyük iş).

Değişmez kurallar:
  * Duygusal/ağır konuşma asla bölünmez: seviye her zaman "dogrudan".
  * Hassas veri (kart, IBAN, anahtar/parola) birden çok sağlayıcıya dağıtılmaz: en çok "uzman".
  * Kaynak baskısı yüksekse veya boş ücretsiz sağlayıcı yuvası 2'den azsa paralellik yoktur.
  * Kota bütçesi (kalan model çağrısı) tahmini çağrıdan azsa seviye kademeli düşürülür.
  * Mod "ucretsiz" ise model politikası "free_only"dir; hakem ücretliye düşmeyi hiçbir koşulda önermez.
  * Karar yalnızca sayısal sinyal adları ve gerekçe kodları taşır; kullanıcı metni karara kopyalanmaz.

Veri: yok (saf hesaplama). Çağıran: ileride Şef/orkestra katmanı. Doğrulayan test: tests/test_hakem.py
"""
from __future__ import annotations

import re
from dataclasses import dataclass

SEVIYELER = ("dogrudan", "uzman", "paralel", "orkestra")
MODLAR = ("ucretsiz", "dengeli", "ucretli")
KAYNAK_BASKISI = ("normal", "yuksek")
MODEL_POLITIKASI = {"ucretsiz": "free_only", "dengeli": "free_first", "ucretli": "inherit"}
MAX_PARALEL = 3          # agent_devir ile aynı: bir parent en çok 3 alt görev
VARSAYILAN_PARALEL = 2   # agent_devir.MAX_ESZAMANLI ile aynı; kaynak/kota izin verdikçe artırılabilir

_LISTE = re.compile(r"(?m)^\s*(?:\d{1,2}[.)]|[-*•])\s+\S")
_ADIM = re.compile(r"\b(önce|sonra|ardından|daha sonra|en son|son olarak|ayrıca|bir de|hem de)\b")
_ARASTIRMA = re.compile(r"\b(araştır|araştırma|kaynak|karşılaştır|incele|derle|güncel|piyasa|alternatif|inceleme)\w*")
_KARSILASTIR = re.compile(r"\b(karşılaştır|kıyasla|hangisi daha)\w*")
_KOD = re.compile(r"\b(kod|python|script|program|fonksiyon|sınıf|html|css|javascript|sql|bug|test yaz|refactor)\w*")
_TASARIM = re.compile(r"\b(mimari|tasarla|planla|proje|sistem|baştan sona|entegre|geliştir|yol haritası)\w*")
_YAZIM = re.compile(r"\b(rapor|makale|sunum|doküman|belge|e-posta|mail|özet|metin yaz)\w*")
_HASSAS = re.compile(
    r"\b\d{13,19}\b"                                   # kart benzeri sayı dizisi
    r"|\btr\d{2}(?:\s?\d{4}){5}\s?\d{2}\b"             # IBAN (TR)
    r"|\b(?:sk|pk|ghp|xox[bp])[-_][a-z0-9_-]{16,}"     # yaygın API anahtarı önekleri
    r"|\baiza[0-9a-z_-]{20,}"                          # Google API anahtarı
    r"|\b(?:şifrem|parolam|pin kodum|cvv)\b",
    re.I,
)

_ALT_SEVIYE = {"orkestra": "paralel", "paralel": "uzman", "uzman": "dogrudan"}


@dataclass(frozen=True)
class HakemKarari:
    seviye: str
    puan: int
    isciler: tuple[str, ...]
    elestirmen: bool
    paralellik: int
    model_politikasi: str
    tahmini_cagri: int
    sinyaller: tuple[str, ...]
    gerekceler: tuple[str, ...]

    def sozluk(self) -> dict:
        """Panel/log için; kullanıcı metni içermez."""
        return {
            "seviye": self.seviye, "puan": self.puan, "isciler": list(self.isciler),
            "elestirmen": self.elestirmen, "paralellik": self.paralellik,
            "model_politikasi": self.model_politikasi, "tahmini_cagri": self.tahmini_cagri,
            "sinyaller": list(self.sinyaller), "gerekceler": list(self.gerekceler),
        }


def _kucuk(metin: str) -> str:
    """Türkçe İ/I farkını düzeltip küçültür (str.lower() 'İ' için bozuk sonuç verir)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def hassas_veri_var(metin: str) -> bool:
    """Kart/IBAN/anahtar/parola benzeri içerik sinyali. Metni saklamaz veya döndürmez.

    Bu yalnızca veri yönlendirme korumasıdır; tam DLP/secret scanner garantisi değildir.
    Yanlış/eksik girdiyi sessizce temiz saymamak için metin olmayan girdi reddedilir.
    """
    if not isinstance(metin, str):
        raise ValueError("hassas veri taraması için metin gerekli")
    return bool(_HASSAS.search(metin))


def tahmini_cagri(seviye: str, paralellik: int = 0) -> int:
    """Seviye için model çağrısı üst sınırı. Kota bütçesiyle karşılaştırılır."""
    n = max(2, paralellik)
    if seviye == "dogrudan":
        return 1
    if seviye == "uzman":
        return 1
    if seviye == "paralel":
        return n + 1          # n işçi + birleştirme
    if seviye == "orkestra":
        return n + 3          # plan + n işçi + eleştirmen + birleştirme
    raise ValueError("bilinmeyen seviye")


def _sinyaller(mesaj: str) -> tuple[int, list[str], dict]:
    """(puan, sinyal adları, rol/parçalanabilirlik bilgisi). Mesaj metni çıktıya kopyalanmaz."""
    m = _kucuk(mesaj)
    puan, adlar = 0, []

    uzun = len(m)
    if uzun >= 1200:
        puan += 3; adlar.append("cok_uzun")
    elif uzun >= 400:
        puan += 2; adlar.append("uzun")
    elif uzun >= 150:
        puan += 1; adlar.append("orta")

    madde = len(_LISTE.findall(mesaj))
    if madde >= 3:
        puan += 3; adlar.append(f"liste:{madde}")
    elif madde == 2:
        puan += 1; adlar.append("liste:2")

    adim = len(_ADIM.findall(m))
    if adim >= 4:
        puan += 2; adlar.append("cok_adim")
    elif adim >= 2:
        puan += 1; adlar.append("adim")

    arastirma = bool(_ARASTIRMA.search(m))
    kod = bool(_KOD.search(m))
    tasarim = bool(_TASARIM.search(m))
    yazim = bool(_YAZIM.search(m))
    karsilastir = bool(_KARSILASTIR.search(m))
    if arastirma:
        puan += 2; adlar.append("arastirma")
    if tasarim:
        puan += 2; adlar.append("tasarim")
    if yazim:
        puan += 1; adlar.append("yazim")
    if kod:
        puan += 1; adlar.append("kod")
    if mesaj.count("?") >= 3:
        puan += 1; adlar.append("cok_soru")

    roller = []
    if arastirma:
        roller.append("arastirmaci")
    if kod:
        roller.append("kodcu")
    if tasarim:
        roller.append("mimar")
    if yazim:
        roller.append("yazar")
    bilgi = {
        "roller": roller,
        "parcalanabilir": madde >= 2 or karsilastir or (arastirma and (yazim or tasarim or kod)),
        "hassas": hassas_veri_var(mesaj),
    }
    return puan, adlar, bilgi


def _seviye(puan: int, parcalanabilir: bool) -> str:
    if puan <= 2:
        return "dogrudan"
    if puan <= 4:
        return "uzman"
    if puan <= 6:
        return "paralel" if parcalanabilir else "uzman"
    return "orkestra"


def degerlendir(
    mesaj: str,
    *,
    sinif: str = "sohbet",
    mod: str = "ucretsiz",
    kaynak_baskisi: str = "normal",
    etkin_agent_sayisi: int = 1,
    saglayici_yuvasi: int = 0,
    kota_butcesi: int | None = None,
    en_cok_paralel: int = VARSAYILAN_PARALEL,
) -> HakemKarari:
    """İsteğin boyutunu ve gereken agent düzenini belirler.

    sinif               router.siniflandir() sonucu: "sohbet" | "kod" | "duygusal".
    mod                 "ucretsiz" (varsayılan) | "dengeli" | "ucretli": yalnız model politikasını etkiler.
    kaynak_baskisi      "yuksek" ise paralellik kapanır (RAM/CPU telemetrisinden gelir).
    etkin_agent_sayisi  Kullanılabilir etkin agent profili sayısı; 0 ise agent çağrılamaz.
    saglayici_yuvasi    Şu an soğumada olmayan, mod politikasına uyan sağlayıcı sayısı (paralel iş sınırı).
    kota_butcesi        Bu iş için harcanabilecek en çok model çağrısı; None = bilinmiyor ve fail-closed.
    en_cok_paralel      Aynı anda çalışacak en çok işçi (1..MAX_PARALEL).
    """
    if not isinstance(mesaj, str):
        raise ValueError("mesaj metin olmalı")
    if mod not in MODLAR:
        raise ValueError("mod ucretsiz, dengeli veya ucretli olmalı")
    if kaynak_baskisi not in KAYNAK_BASKISI:
        raise ValueError("kaynak_baskisi normal veya yuksek olmalı")
    if sinif not in ("sohbet", "kod", "duygusal"):
        raise ValueError("sinif sohbet, kod veya duygusal olmalı")
    en_cok_paralel = max(1, min(MAX_PARALEL, int(en_cok_paralel)))
    saglayici_yuvasi = max(0, int(saglayici_yuvasi))
    etkin_agent_sayisi = max(0, int(etkin_agent_sayisi))

    puan, sinyaller, bilgi = _sinyaller(mesaj)
    seviye = _seviye(puan, bilgi["parcalanabilir"])
    gerekceler: list[str] = [f"puan:{puan}", f"ilk_seviye:{seviye}"]

    def dusur(yeni: str, neden: str) -> None:
        nonlocal seviye
        if SEVIYELER.index(yeni) < SEVIYELER.index(seviye):
            gerekceler.append(f"{neden}:{seviye}->{yeni}")
            seviye = yeni

    if sinif == "duygusal":
        dusur("dogrudan", "duygusal_bolunmez")
    if etkin_agent_sayisi < 1:
        dusur("dogrudan", "etkin_agent_yok")
    if bilgi["hassas"]:
        sinyaller.append("hassas")
        dusur("uzman", "hassas_dagitilmaz")
    if kaynak_baskisi == "yuksek":
        dusur("uzman", "kaynak_baskisi")
    if seviye in ("paralel", "orkestra") and (saglayici_yuvasi < 2 or en_cok_paralel < 2):
        dusur("uzman", "yetersiz_yuva")
    if kota_butcesi is None:
        dusur("dogrudan", "kota_bilinmiyor")

    isciler: tuple[str, ...] = ()
    paralellik = 0
    if seviye in ("paralel", "orkestra"):
        paralellik = min(MAX_PARALEL, en_cok_paralel, saglayici_yuvasi)
        roller = list(bilgi["roller"]) or ["genel"]
        while len(roller) < 2:
            roller.append("genel")
        isciler = tuple(roller[:paralellik])
        paralellik = len(isciler)
    elif seviye == "uzman":
        isciler = (bilgi["roller"][0] if bilgi["roller"] else "genel",)
        paralellik = 1

    if kota_butcesi is not None:
        butce = max(0, int(kota_butcesi))
        while seviye != "dogrudan" and tahmini_cagri(seviye, paralellik) > butce:
            yeni = _ALT_SEVIYE[seviye]
            gerekceler.append(f"kota_butcesi:{seviye}->{yeni}")
            seviye = yeni
            if seviye == "paralel":
                paralellik = max(2, min(paralellik, butce - 1))
                isciler = isciler[:paralellik]
            elif seviye == "uzman":
                isciler, paralellik = isciler[:1] or ("genel",), 1
            else:
                isciler, paralellik = (), 0

    elestirmen = seviye == "orkestra"
    return HakemKarari(
        seviye=seviye, puan=puan, isciler=isciler, elestirmen=elestirmen, paralellik=paralellik,
        model_politikasi=MODEL_POLITIKASI[mod],
        tahmini_cagri=tahmini_cagri(seviye, paralellik),
        sinyaller=tuple(sinyaller), gerekceler=tuple(gerekceler),
    )
