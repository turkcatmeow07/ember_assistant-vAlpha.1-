# -*- coding: utf-8 -*-
"""
"Ember" adını konuşma tanıma çıktısında bulur. Saf Python, ses kütüphanesi gerekmez; test edilebilir.

Tanıyıcı adı sık sık başka duyar: amber, embır, emper, ımber, ambar, "em ber"... Hepsi aynı ünsüz
iskeletine iner (m-b-r), bu yüzden ünlüleri atıp b/p ve m/n farkını sildikten sonra karşılaştırırız.

Yanlış uyanmayı azaltmak için ad yalnızca cümlenin başında sayılır ("Ember saat kaç", "Hey Amber, dur").
Cümle ortasında geçen "amber" bir uyandırma değildir. "ambar" gerçek bir Türkçe sözcük olduğu için
tek başına ya da "hey" ile söylenmedikçe sayılmaz.
"""
import re
from collections import namedtuple

Sonuc = namedtuple("Sonuc", "bulundu komut tur")   # tur: "" | "ad" | "dur"

ON_SOZ = {"hey", "hay", "hei", "ey", "he", "ya", "selam", "merhaba", "sayın", "tamam"}
# Adın ardından gelen çekim ekleri (ünlüsüz iskelet): ember'e, ember'in, ember'den, ember'le
EKLER = {"", "n", "d", "dn", "l", "ln", "nn", "ndn"}
# "em ber", "am ber", "em per" gibi bölünmüş duyulan ikinci parçalar
IKINCI_PARCA = {"ber", "per", "bır", "bir", "bar", "bur", "ır", "r"}
DURDUR = {"dur", "sus", "yeter", "kes", "sessiz", "tamam", "sustur", "bekle"}
ZAYIF = "ambar"     # gerçek sözcük (ambarda, ambarlı...): yalnızca "hey" ile ya da çıplak ve kısa söylenince


def kucult(metin):
    """Türkçe büyük/küçük harf dönüşümü ve noktalama temizliği."""
    t = metin.replace("İ", "i").replace("I", "ı").lower()
    t = t.replace("’", "").replace("'", "")
    return re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)


def iskelet(sozcuk):
    """Ünlüleri atar; b/p ve m/n'yi eşitler: ember, amber, embır, emper, enber -> 'mbr'."""
    s = re.sub(r"[aeıioöuüâîû]", "", sozcuk)
    s = s.replace("p", "b").replace("n", "m")
    # m/n eşitlemesi ek harfini de bozar (ember'in -> mbrm); ek denetimi için ayrı ayrı bakılır
    return s


def _ad_mi(sozcuk):
    """Sözcük 'ember'in bir duyulma biçimi mi? Ek varsa onu da kabul eder."""
    ham = re.sub(r"[aeıioöuüâîû]", "", sozcuk).replace("p", "b")
    if not ham.startswith(("mb", "nb")):
        return False
    ham = "m" + ham[1:]                 # enber -> mbr
    if not ham.startswith("mbr"):
        return False
    return ham[3:] in EKLER


def _bul(tokenler):
    """(ad_sonu_indeksi, zayif_mi) ya da None. Ad cümle başında ya da ön sözden sonra aranır."""
    n = len(tokenler)
    for bas in (0, 1):
        if bas == 1 and (n < 2 or tokenler[0] not in ON_SOZ):
            break
        if bas >= n:
            break
        t = tokenler[bas]
        if _ad_mi(t):
            return bas + 1, t.startswith(ZAYIF), bas == 1
        # bölünmüş: "em ber"
        if bas + 1 < n and tokenler[bas + 1] in IKINCI_PARCA and _ad_mi(t + tokenler[bas + 1]):
            return bas + 2, False, bas == 1
    return None


def adi_bul(metin):
    """
    Metinde uyandırma adı var mı? Dönüş: Sonuc(bulundu, komut, tur).
      komut: adın ardından söylenen söz (boş olabilir)
      tur:   "ad" (normal), "dur" (komut yalnızca dur/sus gibi bir sözse)
    """
    if not metin or not metin.strip():
        return Sonuc(False, "", "")
    tokenler = kucult(metin).split()
    bulgu = _bul(tokenler)
    if not bulgu:
        return Sonuc(False, "", "")
    son, zayif, on_soz_var = bulgu
    if zayif and not on_soz_var:
        # "ambarda", "ambarlı" gibi ekli biçimler ve uzun cümleler ad sayılmaz
        if tokenler[son - 1] != ZAYIF or len(tokenler) > 2:
            return Sonuc(False, "", "")
    komut = " ".join(tokenler[son:]).strip()
    # "ember ember dur" gibi tekrarı at
    while komut and _ad_mi(komut.split()[0]):
        komut = " ".join(komut.split()[1:])
    tur = "dur" if komut in DURDUR else "ad"
    return Sonuc(True, komut, tur)
