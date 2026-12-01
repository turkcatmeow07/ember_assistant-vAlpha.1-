# EMBER — Dosya düzeni geçiş notu

Yeni düzende uygulama kaynakları `app/` altındadır. Kök dizindeki `EMBER.bat`, `KURULUM.bat` ve `KUR.bat` giriş dosyaları olarak kalır. İkincil Windows betikleri `scripts/windows/` içine taşınmıştır.

## Eski konum → yeni konum

| Eski konum | Yeni konum |
|---|---|
| `ember.py`, `router.py`, `apiler.py` ve diğer uygulama `.py` dosyaları | `app/` |
| `araclar/`, `beceriler/`, `hafiza_pilot/` | `app/araclar/`, `app/beceriler/`, `app/hafiza_pilot/` |
| `arayuz.html`, `panel.html`, `gorevler.html` | `app/web/` |
| `ana_metin.txt` | `app/prompts/ana_metin.txt` (yalnızca Ember kişiliği) |
| `test_*.py` | `tests/` |
| İkincil `.bat` dosyaları | `scripts/windows/` |
| Eski paket notları ve tek seferlik yamalar | `docs/history/` |
| `data/` | `app/data/` |

## Eski çalışma kopyasından yerel verileri aktarma

Genel dağıtım ZIP'i kişisel verileri içermez. Kullanıcının kendi kişisel çalışma paketi, yalnızca onun için hazırlanıyorsa `app/kullanici/profil/*.md` dosyalarını bilerek içerebilir; bu ZIP herkese açık depoya veya başka kişiye gönderilmemelidir. Eski proje klasörünü hâlâ saklıyorsan, yalnızca kendi bilgisayarında ve gerektiğinde şu dosyaları yeni konumlarına kopyala:

- `data/apiler.json` → `app/data/apiler.json`
- `data/combolar.json` → `app/data/combolar.json`
- `data/ember_asistan.db` → `app/data/ember_asistan.db`
- `data/araclar.json` → `app/data/araclar.json`
- `data/mcp.json` → `app/data/mcp.json` (önce sunucu komutlarını ve izinleri incele)
- `data/duzeltmeler.txt` → `app/data/duzeltmeler.txt`
- Eski `profil.txt` içeriği → `app/kullanici/profil/` altındaki konu bazlı özel Markdown dosyaları; kaynak profil `app/kullanici/profil_index.json` manifestiyle yönetilir.

`data/ngrok_ember.yml` ve `data/ngrok_erisim.txt` dosyalarını yeni pakete taşıma. Eski ngrok erişimi bu sürümde tamamen emekliye ayrıldı; `X-Forwarded-*` üzerinden gelen istekler uygulama tarafından reddedilir ve eski NGROK başlatıcıları paketten çıkarıldı. Eski tünel hâlâ açıksa eski makinede kapat; daha önce paylaşılmış olabilecek ngrok parolasını ve authtoken'ını iptal et/yenile. API anahtarlarını, authtoken'ı veya parola dosyasını kimseye gönderme.

Log dosyalarını ve eski mikrofon durum dosyalarını aktarmak zorunlu değildir. Yeni uygulama gerektiğinde bunları yeniden oluşturur.

## İlk açılış

1. ZIP'i yeni ve boş bir klasöre çıkar.
2. Kişisel paket kullanılıyorsa profil dosyaları zaten içindedir. Genel paket kullanılıyorsa eski profil içeriğini konu bazlı profil dosyalarına kendin aktar; kişisel ayrıntıları genel depoya ekleme.
3. `KURULUM.bat` dosyasını çalıştır.
4. `EMBER.bat` ile açılışı doğrula.
5. İkincil araçlar için `scripts/windows/` altındaki betikleri kullan.

Orijinal yüklenen ZIP ve önceki çalışma klasörü bu düzenleme sırasında değiştirilmedi.
