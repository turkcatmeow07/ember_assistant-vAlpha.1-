# -*- coding: utf-8 -*-
"""Araç kaydı, risk düzeyleri, güvenli çalıştırma ve denetim günlüğü."""
import concurrent.futures
import json
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

KLASOR = Path(__file__).resolve().parent.parent
GUNLUK_DOSYA = KLASOR / "data" / "arac_gunlugu.jsonl"

OKUMA = "okuma"   # dış dünyayı değiştirmez; modele verilir
ONAY = "onay"     # değiştirir/gönderir; onay ekranı yazılana kadar modele VERİLMEZ
YASAK = "yasak"   # asla

ARAC_SURESI = 40          # sn: bir araç çağrısı en fazla bu kadar sürer
CIKTI_SINIRI = 3000       # karakter: modele giden tek araç çıktısı
AD_DESENI = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

KILIT = threading.RLock()
ARACLAR = {}              # ad -> Arac
_KULLANIM = threading.local()   # bu iş parçacığında kişisel veri taşıyan bir araç çalıştırıldı mı?
_YURUTUCU = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="ember-arac")


@dataclass
class Arac:
    ad: str
    aciklama: str
    parametreler: dict            # JSON Schema (type: object)
    islev: Callable               # islev(**arguman) -> str
    risk: str = OKUMA
    kaynak: str = "yerel"         # "web", "beceri", "mcp:<sunucu>"
    tetik: tuple = field(default_factory=tuple)   # mesajda geçince araçlar açılsın (küçük harf anahtar kelimeler)
    onayli_islev: Callable | None = None  # ONAY için; iptal_olayi parametresiyle yerel onay kapısından çalışır
    kisisel: bool = False         # sonucu kişisel veri (ör. anı notları) taşır; yalnız kişisel veriye izinli sağlayıcıya verilir


def kaydet(arac):
    if not AD_DESENI.match(arac.ad):
        raise ValueError("geçersiz araç adı: " + arac.ad)
    if arac.risk not in (OKUMA, ONAY, YASAK):
        raise ValueError("geçersiz risk: " + arac.risk)
    with KILIT:
        ARACLAR[arac.ad] = arac


def kaynak_temizle(onek):
    """Bir kaynağın (ör. 'mcp:') tüm araçlarını kayıttan düşür; yeniden yüklemeden önce çağrılır."""
    with KILIT:
        for ad in [a for a, x in ARACLAR.items() if x.kaynak.startswith(onek)]:
            del ARACLAR[ad]


def modele_verilenler(kisisel_izinli=True):
    """Yalnızca risk düzeyi 'okuma' olanlar. kisisel_izinli=False: kişisel veri taşıyan araçlar (bellek_ara) hariç;
    model, kişisel veriye izinli olmayan bir sağlayıcıya gidiyorsa bu araçlar ona hiç gösterilmez."""
    with KILIT:
        return [a for a in ARACLAR.values() if a.risk == OKUMA and (kisisel_izinli or not a.kisisel)]


def sema_listesi(kisisel_izinli=True):
    return [{"type": "function", "function": {"name": a.ad, "description": a.aciklama[:600],
                                              "parameters": a.parametreler}}
            for a in modele_verilenler(kisisel_izinli)]


def kisisel_sifirla():
    """Bu iş parçacığında kişisel veri taşıyan araç kullanımı izini temizler (tur başında çağrılır)."""
    _KULLANIM.kisisel = False


def kisisel_kullanildi():
    """kisisel_sifirla()'dan beri bu iş parçacığında kişisel veri taşıyan bir araç çalıştırıldı mı?"""
    return bool(getattr(_KULLANIM, "kisisel", False))


def tetikler():
    return tuple(t for a in modele_verilenler() for t in a.tetik)


def sar(kaynak, metin):
    """Araç çıktısını veri çitine sarar. Çit kaçırma girişimi temizlenir; çıktı kırpılır."""
    metin = str(metin or "")
    metin = metin.replace("<<DIŞ_VERİ", "<DIŞ_VERİ").replace("<<SON>>", "<SON>")
    if len(metin) > CIKTI_SINIRI:
        metin = metin[:CIKTI_SINIRI] + "\n[çıktı kırpıldı]"
    return f"<<DIŞ_VERİ kaynak={kaynak}>>\n{metin}\n<<SON>>"


def _gunluge(kayit):
    try:
        GUNLUK_DOSYA.parent.mkdir(parents=True, exist_ok=True)
        with open(GUNLUK_DOSYA, "a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    except OSError:
        pass   # günlük yazılamıyor diye araç düşmez


def _eksik_zorunlu(sema, arguman):
    gerekli = (sema or {}).get("required") or []
    return [g for g in gerekli if g not in arguman]


def calistir(ad, arguman, kisisel_izinli=True):
    """Model aracı çağırdığında tek geçit. Her zaman metin döner, hata fırlatmaz.
    kisisel_izinli=False iken kişisel veri taşıyan araç çalıştırılmaz (model şemada görmese de uydurup çağırabilir)."""
    t0 = time.time()
    with KILIT:
        arac = ARACLAR.get(ad)
    sonuc, tamam = "", False
    try:
        if arac is None:
            sonuc = "Böyle bir araç yok."
        elif arac.risk != OKUMA:
            sonuc = "Bu araç kapalı: onay ekranı olmadan çalıştırılamaz."
        elif arac.kisisel and not kisisel_izinli:
            sonuc = "Bu araç bu sağlayıcı için kapalı: kişisel veri politikası gönderime izin vermiyor."
        else:
            if arac.kisisel:
                _KULLANIM.kisisel = True      # çalışmadan önce işaretle: sonuç geç ya da hatalı dönse bile iz kalır
            if isinstance(arguman, str):
                try:
                    arguman = json.loads(arguman or "{}")
                except ValueError:
                    arguman = None
            if not isinstance(arguman, dict):
                sonuc = "Argümanlar JSON nesnesi olmalı."
            else:
                eksik = _eksik_zorunlu(arac.parametreler, arguman)
                if eksik:
                    sonuc = "Eksik argüman: " + ", ".join(eksik)
                else:
                    izinli = set((arac.parametreler.get("properties") or {}).keys())
                    if izinli:      # şema biliniyorsa şemada olmayan argümanlar işlevden önce atılır
                        arguman = {k: v for k, v in arguman.items() if k in izinli}
                    gelecek = _YURUTUCU.submit(arac.islev, **arguman)
                    try:
                        sonuc = str(gelecek.result(timeout=ARAC_SURESI))
                        tamam = True
                    except concurrent.futures.TimeoutError:
                        sonuc = f"Araç {ARAC_SURESI} saniyede cevap vermedi."
                    except Exception as e:      # araç hatası modele düz metin olarak gider
                        sonuc = "Araç hatası: " + str(e)[:200]
    finally:
        _gunluge({"t": int(t0), "arac": ad, "kaynak": getattr(arac, "kaynak", "?"),
                  "risk": getattr(arac, "risk", "?"), "tamam": tamam,
                  "ms": int((time.time() - t0) * 1000), "boyut": len(sonuc),
                  "arguman_anahtarlari": sorted(arguman.keys()) if isinstance(arguman, dict) else []})
    return sar(getattr(arac, "kaynak", "araç"), sonuc)


def durum_ozeti():
    with KILIT:
        return [{"ad": a.ad, "kaynak": a.kaynak, "risk": a.risk,
                 "modele_verilir": a.risk == OKUMA, "aciklama": a.aciklama[:120]}
                for a in ARACLAR.values()]
