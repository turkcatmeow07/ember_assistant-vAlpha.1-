# İlk düzenlemeler — çalışma kopyası

**Durum tarihi:** 24 Kasım 2026

## Yapılanlar

- Kullanıcının gönderdiği `ember.zip` değiştirilmeden bırakıldı; `/mnt/data/EMBER_Gelistirme/` altında ayrı bir geliştirme kopyası oluşturuldu.
- ZIP içindeki API anahtarlarının gerçek değerleri geliştirme kopyasına taşınmadı. `data/apiler.json` içinde sadece sağlayıcı ayarları/boş anahtar alanı bırakıldı.
- `apiler.py`, yeni anahtarları `keyring` arka ucunda saklıyor; `data/apiler.json` yalnızca anahtar referansını saklıyor. Windows'ta bu, Windows Kimlik Bilgisi Kasası backend'i üzerinden çalışacak.
- Eski sürümde düz metin olarak saklanmış bir anahtar bulunursa ve güvenli backend kuruluysa ilk okuma sırasında Credential Manager'a taşınır.
- Keyring yoksa yeni API anahtarı düz metin olarak yazılmıyor; anlaşılır hata döndürülüyor.
- `KURULUM.bat` eklendi; Python 3.11+ ile proje için ayrı `.venv` oluşturup temel bağımlılıkları kurar.
- `GUVENLI_GUNCELLE.bat` eklendi.
- `KUR.bat`, ses bağımlılıklarını `requirements-voice.txt` üzerinden kuracak şekilde düzenlendi; EMA Lightning paket bildirimi eklendi.
- `requirements.txt`, `requirements-dev.txt`, `requirements-voice.txt` eklendi.
- `pytest.ini` ile test keşfi `test_*.py` dosyalarına sınırlandı; donanım gerektiren `ses_test.py` normal birim testlerinin arasına alınmıyor.
- `en2tr_phonetic.py` içindeki özel telaffuz sözlüğü `respell()` tarafından da dikkate alınacak şekilde düzeltildi.
- `.gitignore` ve `.graphifyignore` eklendi; özel profil, API ayarları, `.env` dosyaları, anahtar/sertifika dosyaları, log, Vosk modeli, cache ve generated graph dışarıda tutuluyor.
- Kullanıcının JARVIS replikleri arşivi `docs/` altına eklendi. Henüz otomatik sistem prompt'una karıştırılmıyor.
- Graphify ve kişisel hafıza (Cognee pilotu) kapsamı ayrı dokümante edildi.

## Test

İlk temel paket sonrası `python -m pytest -q --disable-warnings` sonucu: **178 passed**. Mikrofon kontrolü ve sesli mikrofon komutları eklendikten sonraki son sonuç: **187 passed**.

Testlerde Windows Credential Manager yerine izole, bellekte çalışan sahte keyring kullanıldı. Gerçek Windows backend'i bu çalışma ortamında doğrulanmadı. Mikrofon, hoparlör ve EMA Lightning gerçek donanım testi de yapılmadı.

## Ağ nedeniyle tamamlanamayan adım

`uv tool install graphifyy` denendi fakat bu çalışma ortamında PyPI DNS/ağ erişimi olmadığı için paket indirilemedi. Proje için `.graphifyignore` hazırlandı. Graphify kurulumu Windows bilgisayarda internet erişimi varken yapılacak.

## Kullanıcı tarafında yapılacak zorunlu güvenlik işi

İlk gönderilen arşiv API anahtarı içerdiği için eski anahtarı sağlayıcı panelinde iptal edip yenisini oluştur. Sonra `GUVENLI_GUNCELLE.bat` çalıştır ve EMBER arayüzündeki API panelinden yeni anahtarı kaydet. Bu kopyada eski anahtarın değeri yoktur.

## Mikrofon arayüzü ve gerçek anahtarı (sonraki geliştirme)

- Üst çubukta hoparlör/TTS kontrolünden ayrı Mikrofon düğmesi ve açık durum göstergesi eklendi.
- Gri: mikrofon kapalı; yeşil: Vosk yerel uyandırma dinlemesi; mavi: komut bekleme/dinleme; turuncu: mikrofon hatası.
- `Ctrl+Alt+M` gerçek mikrofon akışını açıp kapatır; `Ctrl+Alt+E` mevcut uyandırma kısayoludur.
- "Ember mikrofonu kapat" ve "Ember dinlemeyi kapat" sesli komutları mikrofon akışını durdurur.
- `ember_uyanici.py` artık kapalı durumda ses giriş akışını açmaz ve aç/kapat isteğinde ses akışını bırakır.
- `GRAPHIFY_KUR.bat` isteğe bağlı geliştirici kurulumu eklendi; Codex becerisini proje kapsamına kurar.
- Son testler: **187 passed**; arayüz JavaScript'i `node --check` ile doğrulandı.

## Henüz başlamayan geliştirmeler

Graphify kod grafiğinin gerçek üretimi (kullanıcı Windows/Codex ortamında), Cognee kişisel hafıza pilotunun kurulması ve davranış testleri, MCP/PydanticAI entegrasyonu, kişisel hafızanın otomatik çıkarılması, görev/takvim/e-posta, dosya ve masaüstü otomasyonu. Bunlar aşama planına göre tek tek yapılacak.
