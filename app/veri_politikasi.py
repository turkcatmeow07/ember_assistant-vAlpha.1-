# -*- coding: utf-8 -*-
"""
EMBER veri politikası: kişisel veri içeren bir görevin hangi sağlayıcıya gidebileceğine karar verir.

Bu modül iş yapmaz, model çağırmaz, ağa çıkmaz, dosya okumaz/yazmaz ve yetki vermez. Yalnızca
"bu görev bu sağlayıcıya gönderilebilir mi?" sorusuna kural tabanlı ve açıklanabilir bir cevap üretir.
Kararı uygulayan katman (router/Şef) ve onay arayüzü ayrıdır; buradaki "izinli" sonucu araç, onay veya
ücret izni anlamına gelmez.

Sağlayıcı veri sınıfı (`veri_sinifi`):
  dogrulanmis_gizli        Kullanım şartı kaynağında doğrulanmış: veri eğitimde kullanılmaz.
  egitimde_kullanilabilir  Veri eğitimde kullanılabilir (ücretsiz katmanlarda sık görülür).
  bilinmiyor               Doğrulanmadı. Etiketi olmayan her sağlayıcı budur (varsayılan).
  Yerel adres (localhost) sınıfı yükseltmez: yerel bir yönlendirici (ör. 9Router) isteği bulut
  sağlayıcıya iletebilir. Sınıfı yalnızca kullanıcı açıkça işaretler.

Kişisel veri modu (CLI izin modları gibi):
  blocked         Doğrulanmamış sağlayıcıya kişisel görev hiç gitmez. Geçersiz/okunamayan mod da bu sayılır (fail-closed). (varsayılan)
  needs_approval  Gitmeden önce kullanıcı ne gideceğini görüp onaylar; karar çağırana "onay_gerekli" döner.
  always_allow    Kullanıcı bu sağlayıcıya (veya genel olarak) kişisel görev gönderilmesine açıkça izin verdi.
  Mod genel varsayılan olarak verilir; sağlayıcı kaydındaki `kisisel_veri_modu` onu o sağlayıcı için ezer.
  Bu mod saf karar üretir ve kendisi onay vermez. Onay callback'i olmayan çağıran "onay_gerekli"yi
  "engelli" gibi uygular. Router'da yalnız yerel ana sohbet callback'i tam gövdeyi gösterip tek sağlayıcıya
  tek çağrıyı onaylatabilir; agent/uzak/doğrudan çağrı kapalı kalır.

Değişmez kurallar:
  * Kişisel veri yoksa (kisisel=False ve hassas=False) sınıf ve mod önemsizdir: izinli.
  * dogrulanmis_gizli sağlayıcıya kişisel görev gidebilir.
  * Etiketi olmayan, geçersiz veya okunamayan sınıf "bilinmiyor" sayılır; geçersiz mod "blocked" sayılır.
  * Hassas veri (kart, IBAN, anahtar/parola) doğrulanmamış sağlayıcıya sessizce gitmez: always_allow olsa bile
    en iyi ihtimalle "onay_gerekli" döner; blocked ise engellenir. Hassas deseni tespit etmek çağıranın işidir
    (örneğin hakem.py sinyali); bu modül metin görmez.
  * Karar yalnızca sınıf/mod/gerekçe kodları taşır; kullanıcı metni, sağlayıcı adresi veya anahtar taşımaz.
  * Bu modül apiler/router/hakem içe aktarmaz; bağımlılık tek yönlüdür (onlar bunu çağırır).

Veri: yok (saf hesaplama). Çağıran: router (süzgeç) ve apiler (alanlar); ileride Şef (7B.4). Doğrulayan test: tests/test_veri_politikasi.py
"""
from __future__ import annotations

from dataclasses import dataclass

VERI_SINIFLARI = ("dogrulanmis_gizli", "egitimde_kullanilabilir", "bilinmiyor")
MODLAR = ("blocked", "needs_approval", "always_allow")
VARSAYILAN_SINIF = "bilinmiyor"
VARSAYILAN_MOD = "blocked"     # yalnız kullanıcı açıkça değiştirirse gevşer
GECERSIZ_MOD = "blocked"       # geçersiz/okunamayan mod: fail-closed

IZINLI = "izinli"
ONAY_GEREKLI = "onay_gerekli"
ENGELLI = "engelli"
SONUCLAR = (IZINLI, ONAY_GEREKLI, ENGELLI)


@dataclass(frozen=True)
class VeriKarari:
    sonuc: str       # izinli | onay_gerekli | engelli
    sinif: str       # sağlayıcının etkin veri sınıfı
    mod: str         # uygulanan etkin mod
    neden: str       # kısa gerekçe kodu; kullanıcı metni içermez

    def sozluk(self) -> dict:
        """Panel/log için; kullanıcı metni ve sağlayıcı sırrı içermez."""
        return {"sonuc": self.sonuc, "sinif": self.sinif, "mod": self.mod, "neden": self.neden}


@dataclass(frozen=True)
class RotaAyrimi:
    izinli: tuple[str, ...]
    onay_gerekli: tuple[str, ...]
    engelli: tuple[str, ...]

    def sozluk(self) -> dict:
        return {"izinli": list(self.izinli), "onay_gerekli": list(self.onay_gerekli),
                "engelli": list(self.engelli)}


def sinif_oku(saglayici) -> str:
    """Sağlayıcı sözlüğünün veri sınıfı. Etiket yok/geçersiz/sözlük değil -> 'bilinmiyor'.
    Yerel adres veya başka hiçbir alan sınıfı yükseltmez."""
    if not isinstance(saglayici, dict):
        return VARSAYILAN_SINIF
    deger = saglayici.get("veri_sinifi")
    return deger if isinstance(deger, str) and deger in VERI_SINIFLARI else VARSAYILAN_SINIF


def etkin_mod(saglayici, varsayilan_mod: str = VARSAYILAN_MOD) -> str:
    """Sağlayıcıya özel mod varsa o, yoksa genel varsayılan. Geçersiz herhangi bir değer 'blocked' olur."""
    if isinstance(saglayici, dict) and saglayici.get("kisisel_veri_modu") is not None:
        ozel = saglayici.get("kisisel_veri_modu")
        return ozel if isinstance(ozel, str) and ozel in MODLAR else GECERSIZ_MOD
    return varsayilan_mod if isinstance(varsayilan_mod, str) and varsayilan_mod in MODLAR else GECERSIZ_MOD


def _bool(ad: str, deger) -> bool:
    if not isinstance(deger, bool):
        raise ValueError(f"{ad} bool olmalı")
    return deger


def karar_ver(saglayici, *, kisisel: bool, hassas: bool = False,
              varsayilan_mod: str = VARSAYILAN_MOD) -> VeriKarari:
    """Görev bu sağlayıcıya gönderilebilir mi?

    saglayici       apiler.sag_sozlugu() biçimli sözlük (veri_sinifi, kisisel_veri_modu alanları isteğe bağlı).
    kisisel         Göreve kişisel hafıza/profil bağlamı eklendi mi (çağıran belirler).
    hassas          Kart/IBAN/anahtar/parola deseni görüldü mü (çağıran belirler, örn. hakem sinyali).
    varsayilan_mod  Sağlayıcıda özel mod yoksa uygulanacak genel mod.
    """
    kisisel = _bool("kisisel", kisisel)
    hassas = _bool("hassas", hassas)
    sinif = sinif_oku(saglayici)
    mod = etkin_mod(saglayici, varsayilan_mod)

    if not (kisisel or hassas):
        return VeriKarari(IZINLI, sinif, mod, "kisisel_degil")
    if sinif == "dogrulanmis_gizli":
        return VeriKarari(IZINLI, sinif, mod, "dogrulanmis_gizli")
    if mod == "blocked":
        return VeriKarari(ENGELLI, sinif, mod, "dogrulanmamis_blocked")
    if hassas:
        # Gizli bilgi doğrulanmamış sağlayıcıya sessizce gitmez: her seferinde kullanıcı görür.
        return VeriKarari(ONAY_GEREKLI, sinif, mod, "hassas_her_seferinde_onay")
    if mod == "needs_approval":
        return VeriKarari(ONAY_GEREKLI, sinif, mod, "dogrulanmamis_onay_ister")
    return VeriKarari(IZINLI, sinif, mod, "dogrulanmamis_always_allow")


def gonderilebilir(karar: VeriKarari, onaylandi: bool = False) -> bool:
    """Karar gönderime izin veriyor mu? 'onay_gerekli' yalnızca kullanıcı bu istek için onayladıysa True.
    Onay bilgisi çağıranın güvenilir onay kuyruğundan gelmelidir; modelin çıktısı onay sayılmaz."""
    if not isinstance(karar, VeriKarari):
        return False
    if karar.sonuc == IZINLI:
        return True
    if karar.sonuc == ONAY_GEREKLI:
        return onaylandi is True
    return False


def rotayi_ayir(rota, saglayicilar, *, kisisel: bool, hassas: bool = False,
                varsayilan_mod: str = VARSAYILAN_MOD) -> RotaAyrimi:
    """Router sırasını (sağlayıcı kimlikleri) üç gruba ayırır; her grupta sıra korunur.
    saglayicilar'da olmayan kimlik fail-closed olarak engellenir."""
    kisisel = _bool("kisisel", kisisel)
    hassas = _bool("hassas", hassas)
    saglayicilar = saglayicilar if isinstance(saglayicilar, dict) else {}
    izinli, onay, engelli = [], [], []
    for kimlik in rota or ():
        if kimlik not in saglayicilar:
            engelli.append(kimlik)
            continue
        karar = karar_ver(saglayicilar[kimlik], kisisel=kisisel, hassas=hassas, varsayilan_mod=varsayilan_mod)
        {IZINLI: izinli, ONAY_GEREKLI: onay, ENGELLI: engelli}[karar.sonuc].append(kimlik)
    return RotaAyrimi(tuple(izinli), tuple(onay), tuple(engelli))
