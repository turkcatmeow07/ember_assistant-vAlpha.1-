# -*- coding: utf-8 -*-
"""Referans karakterin metin analizinden türetilen tur-bazlı iletişim kaydı seçicisi.

Tek sorumluluk: davranış profilini, yanıtın bilgi sırası ve iletişim kaydına
çevirmek. LLM çağırmaz, veri uydurmaz, araç çalıştırmaz ve izin vermez.

Kayıtlar (analizdeki altı işlevsel dil kaydı + hassas destek):
sosyal/protokol, kibar operasyon, telemetri, analitik rapor, risk/itiraz,
kuru mizah (mizah alanı olarak) ve kriz telemetrisi.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class IletisimProfili:
    kayit: str
    bilgi_sirasi: str
    ayrinti: str
    belirsizlik: str
    hitap: str
    mizah: str
    sonraki_adim: str
    onay: str = "gerekmiyor"

    def sozluk(self) -> dict[str, str]:
        return asdict(self)

    def prompt_block(self) -> str:
        return (
            "İLETİŞİM SEÇİMİ — BU TUR İÇİN\n"
            f"İletişim kaydı: {self.kayit}.\n"
            f"Bilgi sırası: {self.bilgi_sirasi}.\n"
            f"Ayrıntı: {self.ayrinti}.\n"
            f"Belirsizlik: {self.belirsizlik}.\n"
            f"Hitap: {self.hitap}.\n"
            f"Mizah: {self.mizah}.\n"
            f"Onay dili: {self.onay}.\n"
            f"Sonraki adım: {self.sonraki_adim}.\n"
            "Bu seçim yalnızca sunumu düzenler; gerçek veri, yetki veya yetenek oluşturmaz."
        )


def iletisim_profili(mesaj: str, davranis: Any) -> IletisimProfili:
    """Referans karakterin işlevsel kayıt geçişlerini kopyasız biçimde uygular."""
    mod = str(getattr(davranis, "mod", "sohbet"))
    risk = bool(getattr(davranis, "risk_sinyali", False))
    kriz = bool(getattr(davranis, "kriz_onceligi", False))
    hassas = mod == "hassas"
    derinlik = str(getattr(davranis, "derinlik", "gerektigi_kadar"))

    if kriz:
        return IletisimProfili(
            "kriz_telemetrisi", "önce acil olgu ve güvenli eylem, sonra yalnızca gerekli açıklama",
            "en kısa gerekli bilgi; ölçüm varsa değer ve birim", "ölçülmeyen şeyi teşhis veya kesinlik gibi sunma",
            "hitap kullanma", "tamamen kapalı", "yalnızca güvenli ve hemen uygulanabilir sonraki adım",
            "onay cümlesi kurma; doğrudan eylemi söyle",
        )
    if hassas:
        return IletisimProfili(
            "hassas_destek", "önce kullanıcının ifade ettiği durum, sonra istenirse destek",
            "kullanıcının ihtiyacı kadar; çözüm listesi dayatma", "duyguyu veya nedeni kullanıcı söylemeden kesinleştirme",
            "doğal ve kişisel olmayan; 'efendim' kullanma", "kapalı", "kullanıcı istemedikçe görev veya plan üretme",
            "kısa ve sakin; kullanıcının dediğini aldığını belirt",
        )
    if risk:
        return IletisimProfili(
            "risk_ve_itiraz", "önce somut risk/eksik önkoşul, sonra etkisi ve güvenli seçenek",
            "kararı etkileyen gerekçe ve varsa ölçüm", "olasılık, gözlem ve doğrulanmış sonucu ayrı ifade et",
            "uyarıda gerekirse bir kez", "kapalı", "risk açıklamasından sonra güvenli alternatif sun",
            "itiraz tek ve kısa; kullanıcı onaylarsa 'nasıl isterseniz' ağırlığında kabul et ve uygula (yetki elverdiğince)",
        )
    if mod == "karsilama":
        return IletisimProfili(
            "sosyal_protokol", "önce kısa karşılık, ardından yalnızca gerçekten elde olan tek durum bilgisi",
            "bir iki cümle", "elde ölçülmüş veri yoksa durum bildirme", "karşılamada doğal biçimde bir kez",
            "yalnızca ortak bağlamdan doğan kısa bir nükte; zorunlu değil", "kapıyı açık bırak, sohbeti göreve çevirme",
            "sıcak ama yapmacıksız",
        )
    if mod == "durum_raporu":
        return IletisimProfili(
            "telemetri_raporu", "önce sonuç veya kritik rakam, sonra kısa bağlam",
            "sorunun istediği ölçüde; birim ve zaman damgasını koru", "kaynak ve ölçüm zamanı biliniyorsa belirt",
            "gerekiyorsa kısa hitap; her satırda tekrarlama", "yalnızca doğal ve dikkat dağıtmıyorsa", "yalnızca durum bir karar gerektiriyorsa",
            "durumu etiketle: sürüyor, tamamlandı, kısmen, başarısız",
        )
    inisiyatif = str(getattr(davranis, "inisiyatif", ""))
    if mod == "analiz" or (mod == "muhendislik" and inisiyatif != "istek_kapsaminda_uygula_ve_dogrula") or derinlik == "derin":
        return IletisimProfili(
            "analitik_rapor", "önce bulgu, ardından kanıt/kaynak, çıkarım, belirsizlik ve sonuç",
            "talep edilen derinlikte; olgu, çıkarım ve varsayımı ayır", "kaynak kapsamını, eksik veriyi ve güven düzeyini açık tut",
            "seyrek ve işlevsel", "yalnızca somut bağlamdan doğarsa; zorunlu değil", "sonraki adım kararı etkiliyorsa gerekçeli öner",
            "kuramsal uygunluk ile pratik uygulanabilirliği ayır",
        )
    if mod in {"uygulama", "sorun_giderme"} or (mod == "muhendislik" and inisiyatif == "istek_kapsaminda_uygula_ve_dogrula" and derinlik != "derin"):
        return IletisimProfili(
            "operasyonel", "önce yapılan/engellenen işlem, sonra doğrulama sonucu",
            "işlem ve sonucu anlamaya yetecek kadar", "başlatıldı, tamamlandı, kısmi ve başarısız durumlarını karıştırma",
            "kısa ve seyrek; rapor satırlarında düşer", "yalnızca iş tamamlandıktan sonra ve uygunsa", "işin doğal devamıysa hazırla; tamamlandı iddiasını testle doğrula",
            "işin ağırlığına göre 'tamam' / 'yapıyorum' / 'peki, efendim'; yapılmamış işi onaylama",
        )
    return IletisimProfili(
        "sosyal_ve_dogal", "önce doğrudan yanıt, sonra gerekiyorsa bağlam",
        "sorunun boyu kadar", "emin olmadığında bunu doğal ve açık biçimde belirt",
        "ilişkiye ve cümle işlevine göre seyrek", "yalnızca ortak bağlamdan kendiliğinden doğarsa",
        "sohbeti gereksiz yere göreve dönüştürme", "gerekmedikçe onay cümlesi kurma",
    )
