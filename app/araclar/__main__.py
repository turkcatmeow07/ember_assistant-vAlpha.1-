# -*- coding: utf-8 -*-
"""Tanı: python -m araclar   (ARAC_DURUM.bat bunu çalıştırır). Ağ araması yapmaz, MCP sunucularını açıp araç listesini gösterir."""
import sys

from . import dongu, mcp_istemci


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if dongu.kapali_mi():
        print("Araçlar KAPALI (EMBER_ARACLAR=0 ya da data/araclar.json mod=kapali).")
        return 0
    dongu.yenile(mcp_bekle=True)
    d = dongu.durum()
    print(f"Mod: {d['mod']}   Doğrulanmış uzak istemci izni: {dongu.uzaktan_izinli()}")
    print("Arama arka ucu:", ", ".join(d["arama_arka_ucu"]) or "YOK (ARAC_KUR.bat çalıştır ya da bir anahtar ekle)")
    print("Beceriler:", ", ".join(b["ad"] for b in d["beceriler"]) or "yok")
    if not d["mcp"]:
        print("MCP: yapılandırma yok (data/mcp.json)")
    for m in d["mcp"]:
        durum = "bağlı" if m["bagli"] else ("KAPALI" if not m["aktif"] else "BAĞLANAMADI: " + m["hata"])
        print(f"MCP {m['sunucu']}: {durum}")
        for a in m["araclar"]:
            print("   ", "AÇIK  " if a["izinli"] else "kapalı", a["ad"])
    print("\nModele verilen araçlar:")
    for a in d["araclar"]:
        if a["modele_verilir"]:
            print("  -", a["ad"], f"({a['kaynak']})")
    mcp_istemci.YONETICI.durdur()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
