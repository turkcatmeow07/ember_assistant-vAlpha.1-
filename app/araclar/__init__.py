# -*- coding: utf-8 -*-
"""
EMBER araç katmanı: internet, skill (beceri) ve MCP.

Tek giriş noktası burası. Router yalnızca şunları kullanır:

    araclar.uygun_mu(mesaj)      -> bu mesajda araçlar modele verilsin mi?
    araclar.hazirla()            -> beceri/MCP/web araçlarını kayda alır, (şema listesi, istem eki) döner
    araclar.calistir(ad, arg)    -> bir aracı güvenli sarmalayıcıyla çalıştırır
    araclar.durum()              -> panel için özet (hangi araç var, hangisi neden kapalı)

Güvenlik ilkeleri (kodda zorlanır, istemde değil):
  1. Modele yalnızca risk düzeyi "okuma" olan araçlar verilir. "onay" düzeyi araçlar, onay ekranı yazılana
     kadar modele hiç gösterilmez (kodda kapalı). "yasak" asla.
  2. MCP araçları varsayılan KAPALI: kullanıcı data/mcp.json içinde araç adını açıkça listelemedikçe görünmez.
  3. Araç çıktısı veridir: <<DIŞ_VERİ>> çitine sarılır, kırpılır, modelin komutu sayılmaz.
  4. Modelin MCP sunucusu eklemesi, yapılandırmayı değiştirmesi ya da komut çalıştırması mümkün değil.
  5. Her çağrı data/arac_gunlugu.jsonl dosyasına yazılır (araç adı, süre, sonuç; argüman DEĞERİ yazılmaz).
Kapatmak için: ortam değişkeni EMBER_ARACLAR=0 ya da data/araclar.json içinde {"mod": "kapali"}.
"""
from . import kayit
from .kayit import calistir, durum_ozeti
from .dongu import uygun_mu, hazirla, tur, istem_eki, yenile, durum, uzaktan_izinli, arka_planda_baslat  # noqa: F401

__all__ = ["kayit", "calistir", "uygun_mu", "hazirla", "tur", "istem_eki", "yenile", "durum", "durum_ozeti",
           "uzaktan_izinli", "arka_planda_baslat"]
