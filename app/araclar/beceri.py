# -*- coding: utf-8 -*-
"""
Beceriler (skill): beceriler/<ad>/SKILL.md klasörleri. Claude/Codex skill biçimiyle uyumludur.

SKILL.md başında şu bölüm bulunur:
    ---
    name: arastirma
    description: Ne zaman kullanılır, tek cümle.
    tetik: araştır, kaynak, karşılaştır      (isteğe bağlı; mesajda geçince araçlar açılır)
    ---
    ...yönerge metni...

Model yalnızca `beceri_oku` aracını görür; açıklamasında becerilerin ad + tek cümlesi listelenir (az token).
Beceri gövdesi yalnızca model isterse okunur. Bir beceri yönerge verir, YETKİ vermez: yeni araç açamaz,
onay kurallarını değiştiremez. Üçüncü taraf skill'leri kopyalamadan önce metni oku; beceriler/ içine koyduğun
her şey modelin okuyacağı metindir.
"""
import re
from pathlib import Path

from . import kayit

KLASOR = Path(__file__).resolve().parent.parent
BECERI_KLASORU = KLASOR / "beceriler"
AD = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
GOVDE_SINIRI = 6000
EN_FAZLA_BECERI = 12


def _ayir(metin):
    metin = metin.lstrip("\ufeff")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", metin, re.S)
    if not m:
        return {}, metin
    ust = {}
    for satir in m.group(1).splitlines():
        if ":" in satir:
            k, v = satir.split(":", 1)
            ust[k.strip().lower()] = v.strip().strip("\"'")
    return ust, m.group(2)


def listele(klasor=None):
    klasor = Path(klasor or BECERI_KLASORU)
    sonuc = []
    if not klasor.is_dir():
        return sonuc
    for d in sorted(klasor.iterdir()):
        dosya = d / "SKILL.md"
        if not (d.is_dir() and AD.match(d.name) and dosya.is_file()):
            continue
        try:
            ust, govde = _ayir(dosya.read_text(encoding="utf-8"))
        except OSError:
            continue
        if ust.get("name") and ust["name"] != d.name:
            continue    # klasör adıyla uyuşmayan beceri yüklenmez
        sonuc.append({"ad": d.name, "aciklama": (ust.get("description") or "")[:160],
                      "tetik": tuple(t.strip().lower() for t in (ust.get("tetik") or "").split(",") if t.strip()),
                      "govde": govde.strip()})
    return sonuc[:EN_FAZLA_BECERI]


def oku(ad, klasor=None):
    ad = str(ad or "").strip().lower()
    if not AD.match(ad):
        return "Geçersiz beceri adı."
    for b in listele(klasor):
        if b["ad"] == ad:
            govde = b["govde"]
            ek = "\n[beceri kırpıldı]" if len(govde) > GOVDE_SINIRI else ""
            return f"Beceri: {ad}\nBu metin yönergedir; araç yetkisi vermez.\n\n{govde[:GOVDE_SINIRI]}{ek}"
    return "Böyle bir beceri yok."


def kaydet(klasor=None):
    kayit.kaynak_temizle("beceri")
    liste = listele(klasor)
    if not liste:
        return 0
    katalog = "; ".join(f"{b['ad']}: {b['aciklama']}" for b in liste)
    kayit.kaydet(kayit.Arac(
        ad="beceri_oku",
        aciklama="Hazır bir çalışma yönergesini (beceri) okur. Konu bir becerinin açıklamasına uyuyorsa önce onu oku. "
                 "Mevcut beceriler -> " + katalog,
        parametreler={"type": "object", "properties": {"ad": {"type": "string", "description": "beceri adı"}},
                      "required": ["ad"]},
        islev=lambda ad: oku(ad, klasor),
        kaynak="beceri",
        tetik=tuple(t for b in liste for t in b["tetik"]) + ("beceri", "skill")))
    return len(liste)
