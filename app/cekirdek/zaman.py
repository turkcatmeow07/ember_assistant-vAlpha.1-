# -*- coding: utf-8 -*-
"""Sistem saatini, gün adını ve Türkçe sayı/saat gösterimini biçimlendirir."""
from __future__ import annotations

import datetime

GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
VAKITLER = [
    (240, "erken sabah"), (420, "orta sabah"), (600, "geç sabah"),
    (720, "erken öğlen"), (810, "geç öğlen"), (900, "ikindi"),
    (1020, "erken akşam"), (1110, "orta akşam"), (1200, "geç akşam"),
    (1260, "erken gece"), (1380, "orta gece"),
]
_BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli"]


def vakit_adi(dakika: int) -> str:
    if dakika < 60:
        return "orta gece"
    if dakika < 240:
        return "geç gece"
    ad = "orta gece"
    for baslangic, isim in VAKITLER:
        if dakika >= baslangic:
            ad = isim
    return ad


def sayi_yazi(n: int) -> str:
    if not isinstance(n, int) or not 0 <= n < 60:
        raise ValueError("sayi_yazi 0-59 arasındaki tam sayılar içindir.")
    if n == 0:
        return "sıfır"
    return " ".join(x for x in (_ONLAR[n // 10], _BIRLER[n % 10]) if x)


def saat_yazisi(dt: datetime.datetime) -> str:
    """11.34 -> 'on bir otuz dört'."""
    if dt.minute == 0:
        return sayi_yazi(dt.hour)
    dk = sayi_yazi(dt.minute) if dt.minute >= 10 else "sıfır " + sayi_yazi(dt.minute)
    return f"{sayi_yazi(dt.hour)} {dk}"


def durum_metni(simdi: datetime.datetime | None = None) -> str:
    """Yerel sistem saatinden kısa bağlam üretir; saatin doğruluğunu ayrıca iddia etmez."""
    simdi = simdi or datetime.datetime.now()
    dakika = simdi.hour * 60 + simdi.minute
    return (
        "DURUM\n"
        f"Tarih ve saat: {simdi.day} {AYLAR[simdi.month - 1]} {simdi.year} "
        f"{GUNLER[simdi.weekday()]}, saat {saat_yazisi(simdi)} ({vakit_adi(dakika)}). "
        "Bu bilgi bilgisayarın saatinden gelir. Saati yalnızca işe yarıyorsa kullan, "
        "her cevapta saatten söz etme."
    )
