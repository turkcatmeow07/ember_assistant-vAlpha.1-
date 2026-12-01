# -*- coding: utf-8 -*-
"""EMBER tur davranış motoru.

Persona metnini tek bir dev prompt'a dönüştürmez. Sabit kimlik/rol,
karar ilkeleri, inisiyatif, güvenlik, doğruluk ve iletişim katmanlarını
mevcut mesaj için seçilen çalışma moduyla birleştirir.

Bu modül yalnızca metin sınıflandırır; araç çalıştırmaz, olay izlemiyor
ve arka plan işi başlatmaz.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
import re

KOK = Path(__file__).resolve().parent
KATMAN_KLASORU = KOK / "katmanlar"
MOD_KLASORU = KOK / "modlar"

# Sıralama önemlidir: acil güvenlik, hassas durum ve arıza; genel görev
# veya analiz eşleşmelerinden önce değerlendirilir.
_KRIZ = (
    "yangin", "duman", "kanama", "kan kaybi", "bayildim", "bayiliyor",
    "nefes alamiyorum", "nefes alam", "gogsum agriyor", "kalbim agriyor",
    "ciddi yaralandim", "kaza yaptim", "saldiri altindayim", "evde biri var",
    "kendime zarar", "intihar", "yasamak istemiyorum", "olmek istiyorum",
    "acil yardim", "112'yi ara", "112 ara", "panik atak geciriyorum",
)
_HASSAS = (
    "yorgun", "bunaldim", "umutsuz", "boslukta", "anlami yok", "overthink",
    "kafam karisik", "kafam dolu", "korkuyorum", "kaygiliyim", "uzgunum",
    "moralim bozuk", "yalniz hissediyorum", "istegim yok", "yapasi yok",
)
_ARIZA = (
    "hata ver", "hata al", "calismiyor", "acilmiyor", "bozuldu", "bozuk",
    "crash", "traceback", "exception", "bug", "sorun cikti", "takiliyor",
    "donuyor", "yanlis sonuc", "basarisiz oldu",
)
_MUHENDISLIK = (
    "mimari", "entegr", "sistem", "altyapi", "modul", "servis", "api",
    "llm", "veritabani", "kod tabani", "proje yapisi", "uygulama gelistir",
    "refaktor", "orkestrasyon", "event bus", "dunya modeli", "gorev motoru",
)
_ANALIZ = (
    "analiz", "arastir", "incele", "karsilastir", "degerlendir", "plan",
    "tasarla", "neden", "nasil", "mimari", "harita", "derinlemesine",
    "kapsamli", "ayrintili", "butun", "tamamini", "cozumle", "strateji",
)
_UYGULAMA = (
    "olustur", "yaz", "duzenle", "entegre", "baslat", "kur", "gelistir",
    "uygula", "ekle", "degistir", "tasima", "tasi", "paketle", "uret",
    "hazirla", "duzelt", "sil", "gonder", "yayimla", "calistir", "ekle",
)
_KARSILAMA = (
    "gunaydin", "iyi aksamlar", "iyi geceler", "iyi gunler", "merhaba", "selam",
    "slm", "naber", "nasilsin", "napiyorsun", "ne yapiyorsun", "geri geldim",
    "burdayim", "buradayim", "orada misin", "uyanik misin", "ember",
)
_RAPOR = (
    "durum", "ne kadar", "kac", "yuzde", "tamamlandi mi", "bitti mi",
    "sonuc ne", "rapor", "ne durumda", "saat kac", "hangi asamada",
)
_DERINLIK = ("derinlemesine", "kapsamli", "ayrintili", "butun hepsi", "tamamını", "tamamini", "baştan sona", "bastan sona")
_YUKSEK_RISK = (
    "acil", "tehlike", "riskli", "sil", "silin", "silinecek", "silmek",
    "dosya sil", "klasor sil", "kalici olarak sil", "odeme", "satinal",
    "satın al", "para gonder", "para gönder", "mesaj gonder", "mesaj gönder",
    "paylas", "paylaş", "yayimla", "yayımla",
)


def _norm(metin: str) -> str:
    """Türkçe arama için küçük harfli, aksan sadeleştirilmiş biçim."""
    metin = str(metin or "").casefold()
    ceviri = str.maketrans({"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "İ": "i"})
    return metin.translate(ceviri).replace("i\u0307", "i")


def _var(metin: str, desenler: tuple[str, ...]) -> bool:
    for desen in desenler:
        hedef = _norm(desen)
        # Kısa bir eylem sözcüğünü alt dize olarak aramak (örn. "sil" -> "silik")
        # gereksiz risk sinyali üretir. Bu sözcükte tam kelime sınırı kullanılır.
        if hedef == "sil":
            if re.search(r"(?<!\w)sil(?!\w)", metin):
                return True
        elif hedef in metin:
            return True
    return False


@dataclass(frozen=True)
class DavranisProfili:
    """Bir LLM turunda kullanılacak davranış seçimi.

    `mod` üslup/persona değiştirmez; o turun işleme ve iletişim şeklini belirler.
    """
    mod: str
    temel_sinif: str
    derinlik: str
    inisiyatif: str
    mizah_izinli: bool
    kriz_onceligi: bool
    risk_sinyali: bool

    def sozluk(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=32)
def _katman_oku(dosya: str) -> str:
    yol = (KATMAN_KLASORU / dosya).resolve()
    if KATMAN_KLASORU.resolve() not in yol.parents:
        raise ValueError("Davranış katmanı dizin dışına çıkamaz.")
    return yol.read_text(encoding="utf-8-sig").strip()


@lru_cache(maxsize=16)
def _mod_oku(dosya: str) -> str:
    yol = (MOD_KLASORU / dosya).resolve()
    if MOD_KLASORU.resolve() not in yol.parents:
        raise ValueError("Davranış modu dizin dışına çıkamaz.")
    return yol.read_text(encoding="utf-8-sig").strip()


def davranis_profili(mesaj: str, temel_sinif: str = "sohbet") -> DavranisProfili:
    """Mesaj ve mevcut router sınıfından tur davranışını belirler.

    `temel_sinif` model sağlayıcı rotalamasında kullanılan mevcut `sohbet/kod/duygusal`
    sınıfıdır. Bu motorun `mod` alanı ayrı bir kavramdır.
    """
    metin = _norm(mesaj)
    kriz = _var(metin, _KRIZ)
    hassas = temel_sinif == "duygusal" or _var(metin, _HASSAS)
    ariza = _var(metin, _ARIZA)
    muhendislik = _var(metin, _MUHENDISLIK)
    analiz = _var(metin, _ANALIZ)
    uygulama = _var(metin, _UYGULAMA)
    rapor = _var(metin, _RAPOR)
    # Selamlama yalnızca kısa mesajlarda ve görev/analiz/uygulama içermiyorsa seçilir.
    # "nasılsın" içindeki "nasıl" analiz sinyali sayılmaz.
    gorev_metni = metin.replace("nasilsin", "")
    karsilama = (
        len(metin.split()) <= 6
        and _var(metin, _KARSILAMA)
        and not (
            _var(gorev_metni, _ANALIZ) or _var(gorev_metni, _UYGULAMA)
            or _var(gorev_metni, _MUHENDISLIK) or _var(gorev_metni, _RAPOR)
        )
    )

    if kriz:
        mod = "kriz"
    elif hassas:
        mod = "hassas"
    elif ariza:
        mod = "sorun_giderme"
    elif karsilama:
        mod = "karsilama"
    elif muhendislik and (analiz or uygulama):
        mod = "muhendislik"
    elif analiz:
        mod = "analiz"
    elif uygulama:
        mod = "uygulama"
    elif rapor:
        mod = "durum_raporu"
    elif temel_sinif == "kod":
        mod = "analiz"
    else:
        mod = "sohbet"

    if _var(metin, _DERINLIK) or (mod == "muhendislik" and analiz and uygulama):
        derinlik = "derin"
    elif mod in ("kriz", "hassas", "durum_raporu", "sohbet", "karsilama"):
        derinlik = "gerektigi_kadar"
    else:
        derinlik = "standart"

    if mod in ("muhendislik", "uygulama", "sorun_giderme"):
        inisiyatif = "istek_kapsaminda_uygula_ve_dogrula"
    elif mod == "analiz":
        inisiyatif = "sonraki_makul_adimi_ve_secimi_goster"
    elif mod == "durum_raporu":
        inisiyatif = "yalnizca_kaynakli_durum_bildir"
    elif mod in ("kriz", "hassas"):
        inisiyatif = "guvenlik_ve_kullanicinin_anlik_ihtiyaci"
    else:
        inisiyatif = "dogal_yanit_ver_gorev_uydurma"

    risk = _var(metin, _YUKSEK_RISK)
    mizah = not (kriz or hassas or risk)
    return DavranisProfili(
        mod=mod,
        temel_sinif=str(temel_sinif or "sohbet"),
        derinlik=derinlik,
        inisiyatif=inisiyatif,
        mizah_izinli=mizah,
        kriz_onceligi=kriz,
        risk_sinyali=risk,
    )


_MOD_DOSYALARI = {
    "sohbet": "sohbet.txt",
    "karsilama": "karsilama.txt",
    "durum_raporu": "durum_raporu.txt",
    "analiz": "analiz.txt",
    "muhendislik": "muhendislik.txt",
    "uygulama": "uygulama.txt",
    "sorun_giderme": "sorun_giderme.txt",
    "hassas": "hassas.txt",
    "kriz": "kriz.txt",
}


def istem_eki(mesaj: str, temel_sinif: str = "sohbet") -> str:
    """Sabit çalışma katmanları + tek tur modu için sistem istemi eki."""
    profil = davranis_profili(mesaj, temel_sinif)
    sabit_dosyalar = (
        "01_kimlik_ve_rol.txt",
        "02_muhakeme_ve_karar.txt",
        "03_inisiyatif_ve_ongoru.txt",
        "04_risk_ve_yetki.txt",
        "05_dogruluk_ve_ozdenetim.txt",
        "06_iletisim_mimarisi.txt",
        "07_nezaket_ve_onay_dili.txt",
    )
    bolumler = ["EMBER DAVRANIŞ MİMARİSİ — v2.0\nBu katmanlar ana persona metninin yerine geçmez; çalışma davranışını tamamlar."]
    bolumler.extend(_katman_oku(ad) for ad in sabit_dosyalar)
    bolumler.append(_mod_oku(_MOD_DOSYALARI[profil.mod]))
    # Referans karakterin metin analizinden türetilen iletişim kaydı, persona'dan ayrı seçilir.
    from .iletisim_profili import iletisim_profili
    bolumler.append(iletisim_profili(mesaj, profil).prompt_block())
    bolumler.append(
        "TUR PROFİLİ\n"
        f"Çalışma modu: {profil.mod}.\n"
        f"Gerekli ayrıntı: {profil.derinlik}.\n"
        f"İnisiyatif: {profil.inisiyatif}.\n"
        f"Mizah kullanılabilir: {'evet, yalnızca doğal biçimde uygunsa' if profil.mizah_izinli else 'hayır'}.\n"
        f"Kriz önceliği: {'yüksek' if profil.kriz_onceligi else 'normal'}.\n"
        f"Risk sinyali: {'var; işlemin etkisini ve onay gereğini kontrol et' if profil.risk_sinyali else 'özel bir risk sinyali eşleşmedi'}.\n"
        "Bu profil otomatik bir gerçeklik kaynağı değildir; kullanıcı mesajından çıkarılan çalışma yönlendirmesidir."
    )
    return "\n\n".join(bolumler)


def kisa_istem_eki(mesaj: str, temel_sinif: str = "sohbet") -> str:
    """Her turda tekrarlanan yedi uzun katman yerine öz ve isteğe göre seçilen kuralı verir."""
    profil = davranis_profili(mesaj, temel_sinif)
    mod_metni = _mod_oku(_MOD_DOSYALARI[profil.mod])
    from .iletisim_profili import iletisim_profili
    iletisim = iletisim_profili(mesaj, profil)
    return "\n".join((
        "KATMAN 2 — MUHAKEME VE KARAR (öz): Kullanıcının amacını belirle; yalnızca ilgili bağlamı kullan. Olgu, çıkarım ve bilinmeyeni ayır. İstek kapsamındaki işi uygula; engel varsa tek soru sor. Sonucu doğrulamadan tamamlandı deme.",
        "KATMAN 4 — RİSK VE YETKİ (öz): Araç yetkisini aşma. Dış dünyada etki, maliyet, veri paylaşımı veya geri dönüşü zor işlem için gerekli onayı al.",
        f"AKTİF MOD: {profil.mod.replace('_', ' ').upper()}\n{mod_metni}",
        f"İLETİŞİM: {iletisim.prompt_block()}",
        f"Tur derinliği: {profil.derinlik}; mizah: {'uygunsa' if profil.mizah_izinli else 'kapalı'}; risk sinyali: {'var' if profil.risk_sinyali else 'yok'}.",
    ))
