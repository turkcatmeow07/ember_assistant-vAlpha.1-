# -*- coding: utf-8 -*-
"""
EMBER combo deposu ve sıralayıcısı (9Router'daki "combo" fikrinin EMBER'e göre küçültülmüş hâli).

Combo = adlı bir düğüm listesi + strateji. Düğüm bir API ya da başka bir combo olabilir (iç içe).
Combo'nun tek işi SIRA üretmektir: hangi API'ler hangi sırayla denensin. Hata yönetimi (429 soğutması,
yedeğe geçiş, akış) hâlâ router.py'dedir; combo onu değiştirmez, yalnızca ona sıra verir.

  fallback     düğümler yazıldığı sırayla denenir (bugünkü "sıra = öncelik" davranışı)
  round_robin  her istekte başlangıç bir kayar: yük API'lere dağılır (ücretsiz kotaları yaymak için)
  weighted     her istekte sıra ağırlığa göre rastgele karılır (ağırlıklı olan daha sık başa gelir)
  free_first   maliyeti "free" olarak doğrulanan API'ler önce, diğerleri sonra denenir

Üç sınıf (sohbet, kod, duygusal) her biri bir combo'ya bağlanabilir. Bağlanmamışsa eski davranış sürer:
apiler.py'deki sıra ve "kapsam" kuralı. Combo boşsa ya da içindeki API'lerin hepsi kapalıysa yine eski
davranışa düşülür: API varsa asistan çalışmalı.

Güvenlik kuralı korunur: "yalnızca sohbet" kapsamlı (küçük/yedek) API'ler, combo içinde olsa bile kod ve
duygusal sınıfa girmez. Combo sırayı belirler, kimin hangi konuya bakacağını değil.

Veri: data/combolar.json. Anahtar içermez; yalnızca API kimliklerine bakar.
"""
import copy
import json
import os
import random
import secrets
import threading
from pathlib import Path

import apiler

KLASOR = Path(__file__).resolve().parent
DOSYA = KLASOR / "data" / "combolar.json"
KILIT = threading.RLock()

STRATEJILER = ("fallback", "round_robin", "weighted", "free_first")
SINIFLAR = ("sohbet", "kod", "duygusal")
OTOMATIK_UCRETSIZ_ONCE = "__auto_free_first__"
OTOMATIK_UCRETSIZ_YALNIZCA = "__auto_free_only__"
OTOMATIK_UCRETSIZ_YALNIZCA_AD = "Otomatik (yalnız ücretsiz)"
MAX_DERINLIK = 4          # combo içinde combo en fazla bu kadar kat
MAX_DUGUM = 50
RNG = random.Random()     # testlerde sabit tohumlu bir Random ile değiştirilir
SAYAC = {}                # round_robin: combo kimliği -> kaç kez sıralandı (bellekte; yeniden başlayınca sıfırlanır)


class ComboHatasi(Exception):
    """mesaj kullanıcıya gösterilir."""


# ---------------------------------------------------------------------------
# Dosya
# ---------------------------------------------------------------------------
def _bos():
    return {"combolar": [], "rotalar": {s: None for s in SINIFLAR}}


def _oku():
    try:
        veri = json.loads(DOSYA.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return _bos()
    if not isinstance(veri, dict):
        return _bos()
    cikti = _bos()
    for c in veri.get("combolar") or []:
        if isinstance(c, dict) and c.get("id") and isinstance(c.get("dugumler"), list):
            cikti["combolar"].append(c)
    rotalar = veri.get("rotalar")
    if isinstance(rotalar, dict):
        for s in SINIFLAR:
            cikti["rotalar"][s] = rotalar.get(s) or None
    return cikti


def _yaz(durum):
    DOSYA.parent.mkdir(exist_ok=True)
    gecici = DOSYA.with_suffix(".tmp")
    gecici.write_text(json.dumps(durum, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(gecici, DOSYA)            # yarım yazılmış dosya kalmasın


def tum():
    """{"combolar": [...], "rotalar": {sınıf: combo kimliği ya da None}} kopyası."""
    with KILIT:
        return copy.deepcopy(_oku())


# ---------------------------------------------------------------------------
# Doğrulama
# ---------------------------------------------------------------------------
def _dugum_temizle(d, api_idleri, combo_idleri, kendi):
    if not isinstance(d, dict):
        raise ComboHatasi("Düğüm biçimi bozuk.")
    tip, kimlik = d.get("tip"), str(d.get("id", ""))
    if tip == "api":
        if kimlik not in api_idleri:
            raise ComboHatasi("Düğümdeki API bulunamadı (silinmiş olabilir).")
    elif tip == "combo":
        if kimlik == kendi:
            raise ComboHatasi("Bir combo kendini içeremez.")
        if kimlik not in combo_idleri:
            raise ComboHatasi("Düğümdeki combo bulunamadı.")
    else:
        raise ComboHatasi("Düğüm türü api ya da combo olmalı.")
    try:
        agirlik = int(d.get("agirlik", 1))
    except (TypeError, ValueError):
        raise ComboHatasi("Ağırlık sayı olmalı.")
    if not 1 <= agirlik <= 100:
        raise ComboHatasi("Ağırlık 1 ile 100 arasında olmalı.")
    return {"tip": tip, "id": kimlik, "agirlik": agirlik}


def _agac_denetle(combolar):
    """Döngü (A → B → A) ve aşırı derinlik varsa ComboHatasi atar."""
    harita = {c["id"]: c for c in combolar}

    def git(kimlik, yol):
        if kimlik in yol:
            halka = yol[yol.index(kimlik):] + [kimlik]
            raise ComboHatasi("Döngü var: " + " → ".join(harita[k]["ad"] for k in halka))
        if len(yol) >= MAX_DERINLIK:
            raise ComboHatasi(f"Combo en fazla {MAX_DERINLIK} kat iç içe olabilir.")
        for d in harita[kimlik]["dugumler"]:
            if d["tip"] == "combo" and d["id"] in harita:
                git(d["id"], yol + [kimlik])

    for kimlik in harita:
        git(kimlik, [])


def _temizle(alan, durum, kendi=None):
    ad = str(alan.get("ad", "")).strip()
    if not ad:
        raise ComboHatasi("Combo adı boş olamaz.")
    if len(ad) > 40:
        raise ComboHatasi("Combo adı en fazla 40 karakter olabilir.")
    if any(c["ad"].casefold() == ad.casefold() and c["id"] != kendi for c in durum["combolar"]):
        raise ComboHatasi("Bu adda bir combo zaten var.")
    strateji = alan.get("strateji", "fallback")
    if strateji not in STRATEJILER:
        raise ComboHatasi("Strateji " + ", ".join(STRATEJILER) + " olmalı.")
    ham = alan.get("dugumler", [])
    if not isinstance(ham, list) or len(ham) > MAX_DUGUM:
        raise ComboHatasi(f"Düğüm listesi en fazla {MAX_DUGUM} öğe olabilir.")
    api_idleri = {e["id"] for e in apiler.tum()}
    combo_idleri = {c["id"] for c in durum["combolar"]}
    dugumler, gorulen = [], set()
    for d in ham:
        t = _dugum_temizle(d, api_idleri, combo_idleri, kendi)
        if (t["tip"], t["id"]) in gorulen:
            raise ComboHatasi("Aynı düğüm bir combo'da iki kez olamaz.")
        gorulen.add((t["tip"], t["id"]))
        dugumler.append(t)
    return {"ad": ad, "strateji": strateji, "dugumler": dugumler}


# ---------------------------------------------------------------------------
# Değişiklikler
# ---------------------------------------------------------------------------
def ekle(alan):
    with KILIT:
        durum = _oku()
        e = _temizle(alan, durum)
        e["id"] = secrets.token_hex(4)
        durum["combolar"].append(e)
        _agac_denetle(durum["combolar"])
        _yaz(durum)
        return copy.deepcopy(e)


def guncelle(kimlik, alan):
    with KILIT:
        durum = _oku()
        e = next((c for c in durum["combolar"] if c["id"] == kimlik), None)
        if e is None:
            raise ComboHatasi("Combo bulunamadı.")
        e.update(_temizle(alan, durum, kimlik))
        _agac_denetle(durum["combolar"])       # kendi kendine bağlanan zincir burada yakalanır
        _yaz(durum)
        return copy.deepcopy(e)


def sil(kimlik):
    with KILIT:
        durum = _oku()
        if not any(c["id"] == kimlik for c in durum["combolar"]):
            raise ComboHatasi("Combo bulunamadı.")
        kullanan = [c["ad"] for c in durum["combolar"]
                    if c["id"] != kimlik and any(d["tip"] == "combo" and d["id"] == kimlik for d in c["dugumler"])]
        if kullanan:
            raise ComboHatasi("Önce şu combo'lardan çıkarın: " + ", ".join(kullanan))
        durum["combolar"] = [c for c in durum["combolar"] if c["id"] != kimlik]
        for s in SINIFLAR:                      # bağlı sınıf varsa eski davranışa döner
            if durum["rotalar"].get(s) == kimlik:
                durum["rotalar"][s] = None
        _yaz(durum)


def rota_ata(sinif, kimlik):
    """sinif için combo seçer; kimlik boşsa bağlantıyı kaldırır (eski davranış)."""
    if sinif not in SINIFLAR:
        raise ComboHatasi("Sınıf sohbet, kod ya da duygusal olmalı.")
    with KILIT:
        durum = _oku()
        if kimlik and kimlik not in (OTOMATIK_UCRETSIZ_ONCE, OTOMATIK_UCRETSIZ_YALNIZCA):
            c = next((x for x in durum["combolar"] if x["id"] == kimlik), None)
            if c is None:
                raise ComboHatasi("Combo bulunamadı.")
            if not c["dugumler"]:
                raise ComboHatasi("Boş combo bir sınıfa bağlanamaz. Önce düğüm ekleyin.")
        durum["rotalar"][sinif] = kimlik or None
        _yaz(durum)


def api_sil(api_kimligi):
    """Silinen API'yi tüm combo'lardan çıkarır (apiler.sil'den sonra çağrılır)."""
    with KILIT:
        durum = _oku()
        degisti = False
        for c in durum["combolar"]:
            kalan = [d for d in c["dugumler"] if not (d["tip"] == "api" and d["id"] == api_kimligi)]
            if len(kalan) != len(c["dugumler"]):
                c["dugumler"], degisti = kalan, True
        if degisti:
            _yaz(durum)


# ---------------------------------------------------------------------------
# Sıralama (router.py'nin kullandığı kısım)
# ---------------------------------------------------------------------------
def _agirlikli_kar(dugumler, rng):
    kalan, cikti = list(dugumler), []
    while kalan:
        x = rng.random() * sum(d["agirlik"] for d in kalan)
        toplam = 0
        for i, d in enumerate(kalan):
            toplam += d["agirlik"]
            if x < toplam:
                cikti.append(kalan.pop(i))
                break
        else:                                   # kayan nokta payı
            cikti.append(kalan.pop())
    return cikti


def _duz_sira(kimlik, harita, ziyaret, derinlik, rng, saglayicilar):
    c = harita.get(kimlik)
    if c is None or kimlik in ziyaret or derinlik >= MAX_DERINLIK:     # çalışırken de döngüye karşı korunur
        return []
    dugumler = list(c["dugumler"])
    if c["strateji"] == "round_robin" and dugumler:
        k = SAYAC.get(kimlik, 0) % len(dugumler)
        SAYAC[kimlik] = SAYAC.get(kimlik, 0) + 1
        dugumler = dugumler[k:] + dugumler[:k]
    elif c["strateji"] == "weighted":
        dugumler = _agirlikli_kar(dugumler, rng)
    sira = []
    for d in dugumler:
        if d["tip"] == "api":
            sira.append(d["id"])
        else:
            sira.extend(_duz_sira(d["id"], harita, ziyaret | {kimlik}, derinlik + 1, rng, saglayicilar))
    gorulen = set()                             # aynı API iki dalda geçiyorsa ilk geçtiği yer sayılır
    sira = [a for a in sira if not (a in gorulen or gorulen.add(a))]
    if c["strateji"] == "free_first":
        # Bu combo'nun kapsamındaki dallar önce ücretsiz olarak işaretlenen API'leri verir.
        # Maliyet bilinmiyorsa ücretsiz kabul edilmez; fallback sırası kendi içinde korunur.
        sira.sort(key=lambda api_id: 0 if saglayicilar.get(api_id, {}).get("maliyet") == "free" else 1)
    return sira


def sirala(kimlik, durum=None, rng=None, saglayicilar=None):
    """Combo'yu düz bir API kimliği listesine açar (iç içe combo'lar dahil)."""
    durum = durum or tum()
    harita = {c["id"]: c for c in durum["combolar"]}
    saglayicilar = saglayicilar if saglayicilar is not None else apiler.router_ayari()["saglayicilar"]
    return _duz_sira(kimlik, harita, frozenset(), 0, rng or RNG, saglayicilar)


def rota(sinif, cfg, rng=None):
    """(sıra, combo adı). Sınıfın combo'su yoksa ya da kullanılabilir API çıkmazsa (None, None):
    router eski davranışa (apiler.py sırası) döner."""
    durum = tum()
    kimlik = durum["rotalar"].get(sinif)
    sag = cfg["saglayicilar"]
    if kimlik in (OTOMATIK_UCRETSIZ_ONCE, OTOMATIK_UCRETSIZ_YALNIZCA):
        # Her etkin API kaydındaki seçili modelin maliyet etiketini kullanır.
        sira = [a for a in cfg["rotalar"].get(sinif, []) if a in sag]
        if sinif != "sohbet":
            sira = [a for a in sira if sag[a].get("kapsam", "hepsi") == "hepsi"]
        if kimlik == OTOMATIK_UCRETSIZ_YALNIZCA:
            sira = [a for a in sira if sag[a].get("maliyet") == "free"]
            return sira, OTOMATIK_UCRETSIZ_YALNIZCA_AD
        # Ücretsizler öne çıkar; unknown/paid sırası korunup yedek olarak kalır.
        sira.sort(key=lambda api_id: 0 if sag[api_id].get("maliyet") == "free" else 1)
        return (sira, "Otomatik (ücretsiz önce)") if sira else (None, None)
    c = next((x for x in durum["combolar"] if x["id"] == kimlik), None) if kimlik else None
    if c is None:
        return None, None
    sira = [a for a in sirala(kimlik, durum, rng, sag) if a in sag]
    if sinif != "sohbet":
        sira = [a for a in sira if sag[a].get("kapsam", "hepsi") == "hepsi"]
    return (sira, c["ad"]) if sira else (None, None)


# ---------------------------------------------------------------------------
# Arayüze giden görünüm
# ---------------------------------------------------------------------------
def gorunum():
    durum = tum()
    api_adlari = {e["id"]: e["ad"] for e in apiler.tum()}
    combo_adlari = {c["id"]: c["ad"] for c in durum["combolar"]}
    for c in durum["combolar"]:
        for d in c["dugumler"]:
            ad = (api_adlari if d["tip"] == "api" else combo_adlari).get(d["id"])
            d["ad"], d["yok"] = ad or "(silinmiş)", ad is None
        c["kullanan"] = [s for s in SINIFLAR if durum["rotalar"].get(s) == c["id"]]
    return durum
