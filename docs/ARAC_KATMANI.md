# EMBER araç katmanı: internet, skill, MCP

Bu katman `app/araclar/` paketidir. EMBER'in sohbet çekirdeğine ek olarak çalışır; kapatılırsa EMBER eskisi gibi çalışır.

## Ne yapar?

| Yetenek | Araç adı | Ne zaman devreye girer |
|---|---|---|
| İnternette arama | `web_ara` | "haber", "dolar", "hava durumu", "araştır", "güncel" gibi kelimeler geçince |
| Sayfa okuma | `web_oku` | Mesajda bir internet adresi varsa ya da model arama sonucunu açmak isterse |
| Beceri (skill) | `beceri_oku` | `app/beceriler/` klasöründeki bir becerinin konusuna uyan mesajlarda |
| MCP araçları | `mcp_<sunucu>_<araç>` | `app/data/mcp.json` içinde izin verdiğin araçlar, kendi tetik kelimelerinle |

Normal sohbette (günaydın, saat kaç, çok yorgunum) araçlar modele hiç verilmez: token harcanmaz, davranış değişmez.
Duygusal ağır mesajlarda araç her zaman kapalıdır.

## Kurulum (bir kez)

1. `scripts/windows/ARAC_KUR.bat` dosyasını çalıştır. `mcp` ve `ddgs` paketlerini EMBER'in kendi ortamına kurar.
2. `scripts/windows/ARAC_DURUM.bat` ile durumu gör. EMBER'i aç. İnternet araması anahtarsız (DuckDuckGo) çalışır. Anahtarsız yol resmî API değildir, bazen kırılır.
3. İsteğe bağlı, daha sağlam arama: Tavily (ücretsiz katman, kart gerekmez) ya da Brave anahtarı al, Windows
   Komut İstemi'nde `setx TAVILY_API_KEY "anahtar"` yaz, EMBER'i yeniden aç. Ücretsiz katman koşulları değişebilir,
   sağlayıcının sayfasından kontrol et.

## Güvenlik kuralları (kodda zorlanır)

- Modele yalnızca "okuma" düzeyi araçlar verilir. Bir şeyi yazan, silen, gönderen araç, onay ekranı yapılana kadar
  hiçbir koşulda modele verilmez.
- MCP araçları varsayılan kapalıdır. Sunucu bağlansa bile araç, adını `okuma_araclari` listesine sen yazmadıkça görünmez.
  Modelin bu listeyi ya da sunucuları değiştirmesi mümkün değil.
- Araç çıktısı `<<DIŞ_VERİ>> ... <<SON>>` çitine sarılır, 3000 karakterde kırpılır. Sayfada "şunu sil" yazsa da komut sayılmaz.
- `web_oku` yerel ağa, `127.0.0.1`'e, özel IP'lere ve bulut meta veri adresine gitmez. Yönlendirmeler her adımda yeniden
  denetlenir. Bağlantı doğrulanan IP'ye sabitlenir.
- Her çağrı `app/data/arac_gunlugu.jsonl` dosyasına yazılır. Arama sorgusu ve argüman değerleri yazılmaz, yalnızca araç adı, süre, sonuç.
- Ngrok üzerinden (uzaktan) gelen sohbetlerde araçlar kapalıdır. Açmak için `app/data/araclar.json` içine `"uzaktan": true` yaz.
  Açarsan uzaktaki sekme, izin verdiğin MCP araçlarıyla bilgisayarındaki verilere ulaşabilir; bunu bilerek yap.

## Ayar dosyası: app/data/araclar.json

```json
{ "mod": "otomatik", "arama": "otomatik", "uzaktan": false }
```

- `mod`: `otomatik` (varsayılan, tetik kelimeyle), `hep` (her mesajda; Groq ücretsiz dakikalık token sınırı çabuk dolar), `kapali`.
- `arama`: `otomatik`, `tavily`, `brave` ya da `ddgs`.
- Acil kapatma: ortam değişkeni `EMBER_ARACLAR=0`.

## MCP sunucusu ekleme

1. `app/data/mcp.ornek.json` dosyasını `app/data/mcp.json` olarak kopyala.
2. `aktif` değerini `true` yap, komutu ve klasörü kendine göre düzenle.
3. `scripts/windows/ARAC_DURUM.bat` dosyasını çalıştır: sunucunun bağlanıp bağlanmadığını ve hangi araçların açık/kapalı olduğunu yazar.
   Sonra EMBER'i yeniden aç.
4. Sunucunun sunduğu araçlardan yalnızca **okuyanları** `okuma_araclari` listesine yaz.

Dikkat: `npx` ile indirilen bir MCP sunucusu senin kullanıcı yetkinle çalışan, başkasının yazdığı koddur. Resmî ya da
güvendiğin paketleri kullan. Sırları (`token`) dosyaya düz yazma: `"ortam": {"TOKEN": "${KASA:ad}"}` yaz, değer ortam
değişkeninden ya da Windows Kimlik Bilgisi Kasası'ndan okunur.

## Beceri (skill) ekleme

`app/beceriler/<ad>/SKILL.md` dosyası oluştur (başında `name`, `description`, isteğe bağlı `tetik` bulunur). Hazır örnek:
`app/beceriler/arastirma/`. Beceri yönerge verir, yetki vermez: yeni araç açamaz.

`EMBER_skill_indirme_baglantilari.md` listesindeki skill'ler **kodlama ajanları** (Claude Code, Codex) içindir; `npx skills add`
onları o ajanın klasörüne kurar, EMBER'e değil. EMBER'e almak için SKILL.md metnini oku, beğenirsen `app/beceriler/` altına kopyala.
Çoğu EMBER'de gerekmez: uyandırma ve ses tanıma kodu zaten var, Windows arayüz kontrolü ise yüksek risklidir ve onay ekranı gelene kadar ertelenir.

## Sınırlar (dürüst liste)

- Groq'ta `gpt-oss-120b` yerel araç çağırmayı destekler; ancak toplulukta araç çağırmanın bazen kararsız olduğu bildirildi
  (`tool_choice` "auto" kullanılıyor). Model araç çağırmazsa EMBER aramasız cevap verir, çökmez.
- Araçlı turlar 2-4 model çağrısı yapar: Groq ücretsiz katmanda dakikada 8 bin token sınırı var, araçlı soruları sık sorma.
- Araçlı cevaplar akmaz, tek parça gelir.
- Takvim, e-posta, dosya yazma, ekran/fare kontrolü yok. Onay ekranı sonraki aşamadır.
