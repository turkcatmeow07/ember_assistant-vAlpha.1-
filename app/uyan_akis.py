# -*- coding: utf-8 -*-
"""
Uyandırıcının karar mantığı. Ses kütüphanesi gerekmez; test edilebilir.

Tanıyıcı iki tür metin verir: konuşma sürerken yarım metin (kismi) ve söz bitince tam metin (son).
  - Yarım metinde ad geçer geçmez uyandırılır: komutun bitmesi beklenmez, sayfa konuşma sürerken açılır.
  - "Ember dur" yarım metinde de hemen kesme sinyali verir: EMBER konuşurken araya girmek gecikmesin.
  - Tam metin komutu taşır. Yalnızca ad söylendiyse sonraki söz (KOMUT_BEKLE içinde) komut sayılır.
"""
import time
from collections import namedtuple

from ad_bul import DURDUR, adi_bul

Eylem = namedtuple("Eylem", "komut tur")    # tur: "ad" | "dur" | "kisayol" (Ctrl+Alt+E: konuşuyorsa sustur, değilse uyandır)

KOMUT_BEKLE = 8.0       # yalnızca ad söylendiyse komutun gelmesi için tanınan süre (sn)


def mikrofon_komutu(metin):
    """Uyandırma sözünden sonraki açık mikrofon komutunu tanır.

    Dönüş: "mikrofon_ac", "mikrofon_kapat" ya da boş metin.
    Mikrofon kapalıyken sesli açma mümkün değildir; bu komut, uyandırıcı
    zaten açıkken yinelenen bir açma isteğini de güvenle karşılar.
    """
    kelimeler = (metin or "").replace("İ", "i").replace("I", "ı").lower().split()
    mikrofon_sozu = any(k.startswith("mikrofon") for k in kelimeler)
    dinleme_sozu = any(k.startswith(("dinleme", "dinlemeyi", "dinlemesini")) for k in kelimeler)
    if not (mikrofon_sozu or dinleme_sozu):
        return ""
    if any(k in {"kapat", "kapatın", "kapatir", "kapatır", "durdur", "durdurun", "kapatabilir", "kapatırmısın"} for k in kelimeler):
        return "mikrofon_kapat"
    if any(k in {"aç", "açın", "ac", "başlat", "başla", "etkinleştir", "etkinleştirsene", "açar", "açarmısın"} for k in kelimeler):
        return "mikrofon_ac"
    return ""


class UyanAkisi:
    def __init__(self, saat=time.time):
        self.saat = saat
        self.komut_bekle = 0.0          # bu zamana dek gelen ilk söz komut sayılır
        self._sozu_sifirla()

    def komut_bekle_ac(self):
        """Kısayolla uyandırıldı: ardından söylenen ilk söz komut sayılır."""
        self.komut_bekle = self.saat() + KOMUT_BEKLE

    def _sozu_sifirla(self):
        self.ad_bildirildi = False      # bu söylemde ad için sinyal gitti mi
        self.dur_bildirildi = False

    def kismi(self, metin):
        """Konuşma sürerken gelen yarım metin. Hızlı tepki: ad uyandırır, 'dur' hemen keser."""
        if not metin:
            return []
        s = adi_bul(metin)
        if not s.bulundu:
            return []
        if s.tur == "dur" and not self.dur_bildirildi:
            self.dur_bildirildi = self.ad_bildirildi = True
            return [Eylem("", "dur")]
        if not self.ad_bildirildi:
            self.ad_bildirildi = True
            return [Eylem("", "ad")]
        return []

    def son(self, metin):
        """Söz bitti. Dönen eylemler sırayla sunucuya gider."""
        metin = (metin or "").strip()
        simdi = self.saat()
        eylemler = []
        s = adi_bul(metin) if metin else None
        if s and s.bulundu:
            if s.komut:
                mic_tur = mikrofon_komutu(s.komut)
                if mic_tur:
                    eylemler.append(Eylem("", mic_tur))
                elif s.tur == "dur":
                    if not self.dur_bildirildi:
                        eylemler.append(Eylem("", "dur"))
                else:
                    eylemler.append(Eylem(s.komut, "ad"))   # ad yarım metinde bildirilmiş olsa da komut ayrıca gider
                self.komut_bekle = 0.0
            else:
                if not self.ad_bildirildi:
                    eylemler.append(Eylem("", "ad"))
                self.komut_bekle = simdi + KOMUT_BEKLE      # ardından gelen söz komuttur
        elif metin and self.komut_bekle > simdi:
            self.komut_bekle = 0.0
            mic_tur = mikrofon_komutu(metin)
            if mic_tur:
                eylemler.append(Eylem("", mic_tur))
            elif metin in DURDUR:
                eylemler.append(Eylem("", "dur"))
            elif len(metin.split()) > 1 or len(metin) > 2:  # tek harflik gürültüyü komut sayma
                eylemler.append(Eylem(metin, "ad"))
        self._sozu_sifirla()
        return eylemler
