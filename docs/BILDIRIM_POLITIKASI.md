# EMBER — Bildirim politikası ve dikkat yönetimi

**Sürüm:** 1.0  
**Tarih:** 26 Kasım 2026  
**Durum:** P2.2 uygulama içi bildirim merkezi tamamlandı; yerel Windows toast bağlayıcısı sonraki aşama.

## 1. Amaç

Bildirim katmanı, EventBus'e gelen her olayı kullanıcıya göstermez. Yalnızca tanınan sistem alarmı ve sensör sağlığı olaylarını sınırlı, tekrarları bastırılmış, kullanıcı tercihleriyle yönetilen bildirimlere dönüştürür.

Bildirim merkezi kişilik veya LLM kararı değildir. Karar deterministik Python koduyla verilir. LLM bir alarmı oluşturamaz, önemini serbestçe yükseltemez veya sessiz saat politikasını aşamaz.

## 2. Dosyalar ve bağlantılar

| Dosya | Sorumluluk |
|---|---|
| `app/cekirdek/notification_policy.py` | Olay şablonları, önem sınıflandırması, sessiz saat hesabı ve ayar doğrulaması |
| `app/cekirdek/notification_center.py` | EventBus aboneliği, tekilleştirme, kalıcı bildirim kutusu, okunma/kapatılma durumu ve SQLite ayarları |
| `app/cekirdek/runtime.py` | Bildirim merkezinin başlatılması, yaşam döngüsü ve API'ye uygun yöntemler |
| `app/ember_arayuz.pyw` | Yerel HTTP GET/POST uçları ve `X-Ember` isteği doğrulaması |
| `app/web/panel.html` | Bildirim merkezi arayüzü, tercih formu ve okunmamış rozeti |
| `tests/test_notifications.py` | Politika, tekrar susturma, sessiz saat, kritik yükseltme, kalıcılık ve yaşam döngüsü testleri |
| `tests/test_arayuz_api.py` | HTTP yetkilendirme, listeleme, okundu/kapatma ve ayar uçları testleri |

## 3. Kaynak olaylar

Yalnızca şu olaylar bildirim taslağına dönüştürülür:

- `system.alert.raised`
- `system.alert.escalated`
- `system.alert.cleared` (açık bildirimi çözüldü durumuna getirir; isteğe bağlı ek bildirim üretir)
- `system.sensor.failed`
- `system.telemetry.unsupported`

Bilinmeyen olay türleri ve bilinmeyen alarm anahtarları atlanır. Dış kaynak metni, kullanıcı mesajı, dosya yolu, API anahtarı veya LLM cevabı bildirim metnine aktarılmaz. Mesajlar sabit şablonlardan oluşturulur; sayısal ölçüm alanları sınırlı biçimde eklenir.

## 4. Önem ve sessiz saatler

- `critical` olaylar sessiz saatleri aşar.
- Warning/info sensör uyarıları sessiz saat içinde kuyruğa alınır ve `available_at` alanında sessiz saat bitişi tutulur.
- Sessiz saatler bilgisayarın yerel saat dilimine göre değerlendirilir; veritabanı zamanları UTC tutulur.
- Sessiz saat aralığı gece yarısını aşabilir (ör. 22:00–07:00).
- Başlangıç ve bitiş aynı saat olamaz; etkinleştirildiğinde ayar reddedilir.
- Bildirim merkezi kapatılırsa yeni bildirim üretilmez. Mevcut kayıtlar silinmez.

Sessiz saatte ertelenen kayıtlar bildirim merkezinde görülebilir; ancak kullanılabilir bildirim sayacına eklenmez. Paneldeki rozet yalnızca gösterim zamanı gelmiş okunmamışları sayar. `deferred_count` ayrıca raporlanır.

## 5. Tekilleştirme ve tekrar bastırma

- Sistem alarmı başına tek aktif bildirim bulunur (`alert:<alert_key>`).
- Aynı alarm tekrar olayı yeni satır oluşturmaz; oluşum sayısı ve son ölçüm güncellenir.
- Warning → critical yükseltmesi aynı kaydı kritik yapar, okunmamışa çevirir ve `available_at` değerini şimdiye alır. Böylece daha önce sessiz saate ertelenmiş veya okunmuş alarmın kritik yükselişi görünür olur.
- `system.alert.cleared` aktif bildirimi `resolved` durumuna geçirir.
- İyileşme için ek bildirim varsayılan olarak kapalıdır; kullanıcı `notify_recovery` ile açabilir.
- Sensör hataları varsayılan 30 dakika tekilleştirilir. Aralık 5–240 dakika arasında ayarlanabilir. Tekrarlar aynı kaydın `occurrences` alanını yükseltir.

## 6. Kalıcı veri

Bildirimler `app/data/ember_core.db` içindeki `notifications` tablosuna; tercihleri `notification_settings` tablosuna yazılır. EventStore ile aynı SQLite dosyası kullanılır ancak tablolar ve sorumluluklar ayrıdır.

Kaydedilen alanlar: olay kimliği, izinli olay tipi, sabit şablon başlığı/mesajı, kategori, önem, durum, oluşum sayısı ve zaman damgaları. Ham olay payload'ı bildirim tablosuna kopyalanmaz.

Varsayılan geçmiş sınırı 100 kayıttır; kullanıcı 20–500 arasında belirleyebilir. Veritabanı uygulamanın yerel `app/data/` alanında kalır ve dağıtım ZIP'ine eklenmez.

## 7. Kullanıcı API'si

Tüm uçlarda `X-Ember: 1` başlığı ve mevcut host/origin kontrolleri zorunludur.

| Uç | İşlem |
|---|---|
| `GET /api/notifications?limit=50` | Bildirimler, sayaçlar ve ayarları döndürür |
| `POST /api/notifications/read` | `{ "id": 12 }` ile tek kaydı okundu; `{ "all": true }` ile tüm okunmamışları okundu işaretler |
| `POST /api/notifications/dismiss` | `{ "id": 12 }` ile kaydı kapatır |
| `POST /api/notifications/settings` | `{ "settings": { ... } }` ile izin verilen tercihleri günceller |

Ayar alanları: `enabled`, `quiet_hours_enabled`, `quiet_start`, `quiet_end`, `notify_recovery`, `sensor_cooldown_minutes`, `max_items`. Bilinmeyen alanlar ve geçersiz tip/değerler reddedilir.

## 8. Arayüz

`/panel#bildirimler` sekmesi üç sayaç, ayar formu, bildirim listesi, okundu işaretleme ve kapatma işlemleri sunar. Panel mevcut yenileme düzeniyle dört saniyede bir veriyi yeniler. İstemci metinleri HTML'e eklemeden önce escape eder.

P2.2'de Windows Action Center toast, sesli uyarı, masaüstü bildirimi veya tarayıcı Notification izni kullanılmaz. Bildirimler uygulama içi kutuda görünür. Bunun ayrı bir yerel bildirim bağlayıcısı olarak tasarlanması gerekir.

## 9. Test ve doğrulama

- Politika/merkez testleri: `tests/test_notifications.py`
- HTTP uçları: `tests/test_arayuz_api.py`
- Tam regresyon: `python -m pytest -q`
- Panel JavaScript sözdizimi: HTML içindeki script `node --check` ile kontrol edilir.

Bu fazın testleri sahte EventBus olayları ve geçici SQLite veritabanları kullanır. Gerçek Windows toast doğrulaması bu sürümün kapsamı değildir.
