# EMBER Core — Dünya modeli, olay omurgası, telemetri ve bildirim yönetimi

**Sürüm:** 0.4  
**Tarih:** 1 Aralık 2026  
**Durum:** P2.2 bildirim merkezi ve uygulama içi panel entegrasyonu tamamlandı. Gerçek Win32 donanım doğrulaması hedef Windows bilgisayarda; Windows Action Center bildirimi sonraki fazda.

## 1. Amaç ve sınırlar

EMBER Core; uygulamanın güvenilir kaynaklardan topladığı durumları, olayları ve her LLM turuna ait ortak bağlamı yöneten katmandır. Bu modüller persona değildir ve tek başına dış dünyada işlem yapma yetkisi vermez.

- `WorldState`: son bilinen, kaynağı ve zamanı belli olguları süreç belleğinde tutar.
- `EventBus`: süreç içi olayları senkron yayınlar ve abonelere iletir.
- `CoreContext`: LLM turu için izinli dünya modeli olgularının sınırlı görüntüsünü hazırlar.
- `TelemetryService`: Windows sensörlerinden düşük frekanslı ölçüm alır ve WorldState'i günceller.
- `ThresholdEngine`: ölçümleri eşik ve histerezis kurallarıyla olay geçişlerine dönüştürür.
- `EventStore`: seçilmiş sistem olaylarını gizlilik filtresiyle SQLite'a yazar.
- `NotificationPolicy`: olay şablonları, önem, sessiz saat ve ayar doğrulamasını deterministik biçimde uygular.
- `NotificationCenter`: tekilleştirme, tekrar bastırma, iyileşme durumu, okunma/kapatılma ve kalıcı bildirim kutusunu yönetir.

P2.2 uygulama içi bildirim kutusunu ve panel API'sini ekler. Henüz Windows Action Center toast, sesli uyarı veya otomatik sistem düzeltmesi yapmaz.

## 2. Dosya haritası

| Dosya | Sorumluluk |
|---|---|
| `app/cekirdek/world_state.py` | `StateFact` ve thread-safe süreç içi dünya modeli |
| `app/cekirdek/event_bus.py` | `Event`, abonelik, wildcard ve sınırlı süreç içi olay geçmişi |
| `app/cekirdek/context.py` | `CoreContext` ve prompt için izinli olguların görüntüsü |
| `app/cekirdek/runtime.py` | `EmberCore`, tekil `CORE`, tur olayları ve telemetri yaşam döngüsü |
| `app/cekirdek/windows_telemetry.py` | Win32 API üzerinden salt-okunur sistem CPU/RAM/disk/pil ve yalnız mevcut süreç için çalışma kümesi/özel bellek adaptörü; süreç listesi taramaz |
| `app/cekirdek/thresholds.py` | Süreklilik, önem yükseltme ve toparlanma histerezisi |
| `app/cekirdek/telemetry_service.py` | Durdurulabilir arka plan örnekleyicisi ve WorldState adaptörü; en son sistem/süreç ölçümleri yalnız süreç içi durum özetinde tutulur |
| `app/cekirdek/event_store.py` | İzin listeli sistem olaylarını SQLite'a kalıcı yazma |
| `app/cekirdek/notification_policy.py` | Bildirim metni, öncelik, sessiz saat ve tercih doğrulaması |
| `app/cekirdek/notification_center.py` | Kalıcı bildirim kuyruğu, tekilleştirme ve kullanıcı durumları |
| `app/ember_arayuz.pyw` | Telemetri/bildirim servislerini başlatır; korumalı bildirim API uçlarını ve yalnız yerel oturuma açık, allowlistli `GET /yerel/telemetri` görünümünü sunar; uyandırıcıyı yalnızca kaydedilmiş yerel mikrofon tercihi açıksa çalıştırır; yerel EMA TTS'i yalnız kullanıcı ses açınca ve rota EMA içeriyorsa yükler; kapanışta HTTP sunucusu/soketi ve Core servislerini sıralı durdurur |
| `app/araclar/dongu.py` | Araç/skill kaydı ve MCP yöneticisi; MCP süreçleri masaüstü açılışında değil, ilk araç değerlendirmesinde başlatılır |
| `app/web/panel.html` | `/panel#bildirimler` bildirim merkezi arayüzü |
| `app/diagnostics/telemetri_test.py` | Tek örnek ve 2-60 Windows sistem örneği tanısına ek olarak `--ember` ile çalışan Ember'ın sabit loopback telemetri uç noktasından en az iki benzersiz uygulama örneğini özetler; toplam süre 600 saniyeyle ve yanıt 8 KiB'yle sınırlı; stdout dışında kayıt yok ve uygulamayı başlatmaz |
| `scripts/windows/TELEMETRI_TEST.bat` | Tanı aracını proje sanal ortamından başlatır |
| `tests/test_telemetry.py` | Adaptör sözleşmesi, eşikler, gizlilik, EventStore ve runtime testleri |

## 3. Veri sözleşmeleri

### 3.1 WorldState / StateFact

Her olgu şu metadata alanlarını taşır:

- `key`: ör. `system.memory`.
- `value`: sınırlı, JSON uyumlu ölçüm.
- `source`: `windows_telemetry` gibi kaynak adı.
- `observed_at`: UTC ölçüm zamanı.
- `expires_at`: isteğe bağlı geçerlilik bitişi.
- `confidence`: 0–1 arası güven katsayısı.
- `trust`: `trusted` veya `untrusted`.
- `sensitivity`: `public`, `personal` veya `secret`.
- `prompt_visible`: LLM bağlamına aktarılması için açık izin.

Prompt'a yalnızca `trusted + public + prompt_visible=True` olgular aktarılır. Varsayılanlar güvenli taraftadır. Telemetri olguları `trusted/public` olarak yazılır ve TTL alır. CPU, bellek, disk ve pil; prompt kotasını aşmamak için aile başına tek özet olguda tutulur.

### 3.2 Event

Olay; benzersiz kimlik, tip, kaynak, UTC zamanı, önem seviyesi, isteğe bağlı korelasyon kimliği ve sınırlı JSON payload taşır. EventBus tam olay adı, `prefix.*` veya `*` aboneliğini destekler. Handler'lar senkron ve kısa çalışmalıdır. Handler hatası diğer aboneleri durdurmaz.

### 3.3 Kalıcı olay sözleşmesi

`EventStore` yalnızca aşağıdaki sistem, agent çalışma ve onay olaylarını saklar:

- `system.alert.raised`
- `system.alert.escalated`
- `system.alert.cleared`
- `system.sensor.failed`
- `system.telemetry.unsupported`
- `agent.run.started`
- `agent.run.finished`
- `agent.approval.pending`
- `agent.approval.approved`
- `agent.approval.cancel_requested`
- `agent.approval.finished`

Sistem olaylarının payload alanları `alert_key`, `metric`, `value`, `threshold`, `unit`, `level`, `previous_level`, `sensor`, `error_type`, `platform`, `reason` ile sınırlandırılır. Agent olayları ayrı allowlist kullanır: çalışma/profil kimliği, görev karakter sayısı, durum, hafıza/model politikası, araç erişimi özeti, süre/hata türü ve sağlayıcı/model etiketi. Sağlayıcı/model etiketleri sır benzeri değerlerden arındırılır. Onay olayları yalnız onay/araç/profil kimliği, istek kaynağı, durum ve süreyi saklar.

Ham kullanıcı mesajı, agent görevi/yanıtı, API anahtarı, dosya yolu, kullanıcı adı, çalışan süreç listesi, dış araç metni, onay parametreleri veya araç sonucu bu depoya yazılmaz. Agent çalıştırması ya da araç yürütmesi başlamadan önce başlangıç audit kaydı kalıcılaştırılamazsa çağrı başlamaz. Varsayılan veritabanı `app/data/ember_core.db`; saklama süresi 30 gün, toplam kayıt üst sınırı 1000 olaydır. Agent ve onay panelleri yalnızca yerel isteklere açıktır; son 50 agent olayı ve bekleyen, süreç belleğindeki onay önizlemeleri gösterilir. Agent araç izin kapısı kapalıdır ve kayıtlı `risk=onay` aracı yoktur. Bu dosya kişisel çalışma verisidir ve ZIP/Git paylaşımına girmez.

## 4. Windows sensör adaptörü

`WindowsTelemetry` standart Python kütüphanesini ve Win32 API'lerini kullanır; `psutil` gibi ilave paket gerektirmez.

| Ölçüm | Kaynak | Alanlar |
|---|---|---|
| CPU | `GetSystemTimes` | toplam kullanım yüzdesi |
| RAM | `GlobalMemoryStatusEx` | yüzde, kullanılan/toplam/kullanılabilir GB |
| Sistem diski | `shutil.disk_usage(SystemDrive)` | kullanılan/boş yüzde, boş/toplam GB |
| Pil | `GetSystemPowerStatus` | pil varlığı, yüzde, AC/şarj/deşarj durumu |

CPU yüzdesi iki sayaç örneğinin farkından hesaplanır. İlk örnek yalnızca sayaç başlangıcıdır ve CPU yüzdesi üretmeyebilir. Pil donanımı yoksa `present=false` verilir. Bir sensör başarısız olduğunda diğer ölçümler yine alınır; snapshot `partial` olabilir. Bütün temel gruplar alınamazsa `error`; Windows dışı platformda `unsupported` döner.

Bilerek toplanmayanlar: CPU sıcaklığı, çalışan süreç listesi, uygulama pencereleri, ağ trafiği, dosya adları, seri numaraları ve kullanıcı/cihaz kimliği. CPU sıcaklığı için her donanımda ortak ve güvenilir bir Win32 API olmadığı için bu sürümde uydurma değer sağlanmaz.

## 5. Örnekleme ve WorldState güncellemesi

Windows üzerinde `app/ember_arayuz.pyw` başlangıcı `CORE.start_telemetry(interval_seconds=30)` çağırır. Telemetri worker'ı daemon thread'dir ve `CORE.stop_telemetry()` ile durdurulur. Uygulamanın diğer platformlarda çalışması etkilenmez; bu durumda sensör adaptörü `unsupported` verir.

Her başarılı/partial örnekte şu özet olgular güncellenir:

- `system.cpu` → `{ "percent": ... }`
- `system.memory` → yüzde ve GB alanları
- `system.disk.system` → sistem diskinin kullanım/boş alanı
- `system.battery` → pil varlığı ve güç durumu

Çağıran sürecin çalışma kümesi ve özel bellek değerleri `TelemetryService.status()["latest_metrics"]["process_memory"]` içinde en son örnek olarak tutulur; WorldState/prompt'a aktarılmaz. Ember içindeki telemetri servisi çağrıldığında bu, Ember sürecinin belleğidir. Bağımsız tanı CLI'si çalıştırılırsa ölçülen süreç CLI'nin kendisidir.

TTL `max(90 saniye, örnekleme aralığının 3 katı)` olarak uygulanır. Böylece worker durursa eski değer sonsuza kadar canlıymış gibi prompt'a taşınmaz. İlk CPU ölçümü hazır değilse CPU olgusu yazılmaz.

`CORE.resource_capacity_status()` paralel alt-agent sınırını yalnızca taze, güvenilir ve herkese açık `windows_telemetry` CPU/RAM olgularından hesaplar. Her iki ölçümden biri yoksa/bayat/geçersizse kapasite `unknown` ve paralel sınır 1'dir. CPU ≥%90, RAM ≥%90 veya kullanılabilir RAM ≤0,5 GB ise `constrained` ve sınır 1; aksi halde `normal` ve kaynak açısından üst sınır 2 olur. Bu kaynak bütçesi sağlayıcı kotasını doğrulamaz; sağlayıcı kota/yuva doğrulaması 7B.2c kapsamındadır ve bu ölçüm kota kanıtı sayılmaz. Karar `CORE.status()` içinde görünür.

### 5.1 Gerçek Ember profil kabulü — 1 Aralık 2026

Uygulama kaydedilmiş mikrofon tercihi kapalı ve uzak erişim devre dışı iken normal açılış yolunda çalıştırıldı; profil sonunda yerel kapatma ucu kullanıldı. `startup`, `idle` ve `usage` fazlarının her birinde 30 saniye aralıklı üç benzersiz Ember telemetri örneği ve üç sistem örneği alındı. Host RAM yüzdesi fazlarda sırasıyla %94, %93, %91 medyan; kullanılabilir RAM 0,21, 0,24, 0,32 GB medyan verdi. Host CPU medyanları %40,3, %33,0 ve %45,0 idi. Ember çalışma kümesi faz başına 33,2–47,6 MB, 47,5–47,8 MB ve 39,1–47,9 MB; özel bellek 23,8–28,2 MB, 28,0–28,6 MB ve 28,6–28,7 MB ölçüldü. Kaynak kapasitesi başlangıçta bir kez `unknown`, sonraki tüm örneklerde `constrained` idi. `usage` yalnız yerel ana sayfa ve `/nabiz` isteğini içerir; sağlayıcı çağrısı yapmaz. Kapasite baskısında alt-agent devri Hakem tarafından doğrudana indirilir; genel kalıcı görev kuyruğu politikası Aşama 8'e aittir. Bu profiller sağlayıcı kotası veya gerçek mikrofon/hoparlör kabulü değildir.

## 6. Eşik ve alarm politikası

`ThresholdEngine` yalnızca geçiş olayları üretir; her örnekte aynı alarmı tekrarlamaz.

| Alan | Uyarı | Kritik | Temizlenme / histerezis |
|---|---|---|---|
| CPU | ≥90%, 3 ardışık örnek | Bu sürümde ayrı kritik seviyesi yok | <80% |
| RAM | ≥90%, 2 ardışık örnek | ≥97% | <85% |
| Sistem diski | boş ≤10% veya ≤5 GB | boş ≤5% veya ≤2 GB | boş >12% ve >6 GB |
| Pil | deşarjda ≤20% | deşarjda ≤10% | >25%, AC'ye bağlanma veya pil bulunmadığının açıkça ölçülmesi |

Eksik pil ölçümü aktif pil alarmını temizlemez. Disk alarmı, hem yüzde hem GB toparlanma sınırı aşılana kadar aktif kalır. Önem seviyesi warning'den critical'e yükseldiğinde `system.alert.escalated`, koşul tamamen düzeldiğinde `system.alert.cleared` yayınlanır.

Alt-agent devrinin kaynak nedeniyle tekil çalıştırıldığı karar `agent.delegation.throttled` olayıyla kaydedilir. EventStore yalnız run/profile kimliği, görev sayısı, kaynak durumu ve istenen/etkin paralellik üstverisini saklar; görev metnini veya ham ölçümleri saklamaz.

## 7. Olay ve bildirim akışı

```text
Windows Win32 API (salt-okunur)
          │ 30 saniye
          ▼
WindowsTelemetry → TelemetryService
          │
          ├──► WorldState (kaynak + UTC zamanı + güven + TTL)
          │
          └──► ThresholdEngine
                    │
                    ▼
                 EventBus
                  │    │
          ┌───────┘    └────────┐
          ▼                    ▼
       EventStore       NotificationPolicy
          │                    │
          │                    ▼
          │             NotificationCenter
          │                    │
          └────────┬───────────┘
                   ▼
          app/data/ember_core.db
          (olay geçmişi + bildirim kutusu)
                   │
                   ▼
          /api/notifications → /panel#bildirimler
```

Olaylar LLM'ye doğrudan talimat olarak eklenmez. LLM sonraki sohbet turunda yalnızca geçerli, prompt görünürlüğü açık sistem olgularını görür. Bildirim metinleri sabit şablonlardan üretilir; ham olay payload'ı bildirim tablosuna kopyalanmaz. Kritik olaylar sessiz saati aşar; normal olaylar sessiz saat bitimine kadar ertelenir. Windows toast bağlayıcısı henüz yoktur.

## 8. Gizlilik ve güvenlik

1. Sensör adaptörü salt-okunurdur; ayar, dosya veya süreç değiştirmez.
2. Ölçümler yalnızca `windows_telemetry` kaynağıyla yazılır.
3. Prompt aktarımı `trusted + public + prompt_visible=True` koşullarına bağlıdır.
4. Dünya modeli süreç belleğindedir; yeniden başlatmada sensörler yeniden ölçerek doldurur.
5. Kalıcı olay deposu izinli sistem alarmı/sensör hata metadata'sını ve içeriksiz agent başlangıç/bitiş audit metadata'sını tutar.
6. Veritabanı saklama süresi ve kayıt sayısı sınırlıdır.
7. P2.2 uygulama içi bildirim kutusu sağlar; Windows toast veya otomatik eylem başlatmaz.
8. Mikrofon/yerel uyandırma ilk kurulumda kapalıdır. Kayıtlı açık tercih olmadan uyandırıcı süreci başlatılmaz; mikrofon izni yalnız yerel kullanıcı kontrolündedir.
9. Süreç belleği salt okunur Win32 sayaçlarından alınır, süreç listesi kullanılmaz ve metrik yalnız geçici telemetri servis durumunda kalır.
10. Sesli yanıt ve yerel EMA TTS ilk açılışta kapalıdır. Yalnız cloud TTS seçiliyse EMA modeli yüklenmez; seçili provider rotası dışına ses isteği gönderilmez.
11. `/yerel/telemetri` yalnız yerel `X-Ember:1` oturumuna açıktır ve uzak istekleri reddeder. Sınırlı yanıt yalnız izinli kaynak ölçümlerini ve kapasite durumunu taşır; sır, içerik, hata ayrıntısı veya kalıcı telemetri kaydı üretmez.

## 9. Bildirim davranışları (P2.2)

- `system.alert.raised` alarm anahtarı başına tek aktif kayda dönüşür; tekrarlar `occurrences` alanını artırır.
- `system.alert.escalated` aynı kaydı critical yapar, okunmamışa çevirir ve sessiz saat ertelemesini kaldırır.
- `system.alert.cleared` kaydı `resolved` yapar; ek iyileşme bildirimi varsayılan olarak kapalıdır.
- Sensör hataları varsayılan 30 dakika bastırılır; kullanıcı aralığı 5–240 dakika arasında ayarlayabilir.
- Sessiz saatler host yerel saatine göre hesaplanır; kritik alarm sessiz saati aşar.
- Bildirim API'si `X-Ember: 1` ister ve `/panel#bildirimler` ekranıyla tüketilir.
- Varsayılan geçmiş 100 kayıtla sınırlıdır; 20–500 aralığında ayarlanabilir.

Ayrıntı ve API şeması `docs/BILDIRIM_POLITIKASI.md` içindedir.

## 10. Bilinçli olarak henüz yapılmayanlar

- Windows Action Center toast / işletim sistemi bildirimi bağlayıcısı ve kullanıcıya ait bildirim kanalı tercihleri.
- Hatırlatıcı zamanlayıcısının bu bildirim merkezine bağlanması.
- Dosya, uygulama, servis ve bağlantı değişikliği üreticileri.
- Dünya modelinin güvenli son durumunun seçilmiş bölümlerini yeniden başlatmada restore etme.
- Kalıcı çok adımlı `TaskManager`, checkpoint/retry ve modelden bağımsız `PolicyEngine`.
- CPU sıcaklığı ve diğer üreticiye özel sensörler.

## 11. Test ve doğrulama

1 Aralık 2026 doğrulaması: `python -m pytest -q` **641 passed, 41 skipped**; atlananlar isteğe bağlı MCP, `cmudict` ve mikrofon bağımlılıklarını ister. Bu turdaki kaynak/iptal testleri **91 passed**; `python -m compileall -q app tests` ve arayüz/panel inline JavaScript kontrolleri önceki doğrulamada başarılıdır. İlk açılış mikrofon tercihi, süreç metriğinin yalnız geçici servis durumunda kalması, kapanışta HTTP/Core temizliği, `/yerel/telemetri` sınırları ve yerel profil istemcisinin allowlist/tekilleştirme davranışı otomatik testlidir. Graphify güncellemesi: **3.042 düğüm, 5.485 bağlantı, 171 topluluk**.

Gerçek Ember `startup`, `idle` ve yerel UI/sağlık `usage` profillerinin her biri 3 benzersiz 30 saniyelik örnekle alındı. Host RAM medyanları %94/%93/%91, kullanılabilir bellek medyanları 0,21/0,24/0,32 GB ve CPU medyanları %40,3/%33,0/%45,0 idi. Ember çalışma kümesi sırasıyla 33,2–47,6 MB, 47,5–47,8 MB ve 39,1–47,9 MB; özel bellek 23,8–28,2 MB, 28,0–28,6 MB ve 28,6–28,7 MB ölçüldü. Kullanım profili LLM veya harici API çağrısı içermedi. Kapasite açılışta bir kez `unknown`, diğer örneklerde `constrained`; gerçek mikrofon/hoparlör kabulü yapılmadı.
