# EMBER — Ürün Sözleşmesi ve Sıralı Proje Planı

**Ad:** Ember  
**Açılımı:** “Even More Brilliant than Expected Right?” — Ember adının eğlenceli açılımı. Ürün iddiası veya yapay zekânın yeteneğine dair garanti değildir.  
**Belge amacı:** Ürün vizyonu, güvenlik sınırları, doğrulanmış mevcut durum ve bundan sonraki tek sıralı geliştirme yolunu tanımlamak. Kod kanıtı olmayan hiçbir özellik tamamlandı sayılmaz.

Durum etiketleri: **MEVCUT** kullanılabilir kod var; **KISMİ** temel var ama kabul/eksik işler bulunuyor; **PLANLANDI** uygulama bekliyor. Test sonucu olmayan cihaz, gerçek API hesabı veya dış sistem davranışı **doğrulanmamış** olarak kalır.

## 1. Vizyon ve ürün vaadi

Ember, kullanıcısını tanıyan ama sınırlarını aşmayan; yazı, ses ve ileride görsel/dosya girdilerini anlayan; sağlayıcıları kullanıcı adına yöneten; bilgiyi gerektiği zaman çağıran; görevleri takip eden ve izin verildiğinde işi yapan kişisel asistan olacak. “Jarvis seviyesi” hedefi tek bir dev model veya sınırsız bilgisayar erişimi değildir. Hedef; süreklilik, bağlam, doğal etkileşim, beceri, kontrollü otomasyon, güvenilir hafıza, çoklu model/ses sağlayıcısı ve anlaşılır durum takibinin birlikte işlemesidir.

**Ember günlük kullanımda şunları yapabilmeli:**

1. İsteği ve amacını anlamalı; belirsizse kısa, hedefli soru sormalı.
2. Günlük sohbeti, planlamayı ve bilgi işini hızlıca çözmeli; işi gereksiz agent'lara bölmemeli.
3. Kullanıcının seçtiği API/model sağlayıcılarından uygun olanı maliyet, yetenek ve tercihlere göre kullanmalı.
4. Konuşma ve kalıcı hafızadan yalnız ilgili parçaları getirmeli; kaynak, tarih ve belirsizliği korumalı.
5. Görevleri başlatma, ilerleme, duraklatma, iptal, hata ve tamamlanma durumlarıyla takip etmeli.
6. Agent, beceri ve bağlı uygulamaları uzmanlık olarak kullanmalı; hiçbiri kendi başına izin sahibi olmamalı.
7. Dışarı etkili eylemden önce ne yapılacağını ve hangi verinin gönderileceğini göstermeli; kullanıcı kararını beklemeli.
8. Metin ve ses arasında doğal geçiş sağlamalı; dikteyi kullanıcı göndermeden asistan eylemine çevirmemeli.
9. Tamamlanmayan işi tamamlandı diye anlatmamalı; kanıtı, kullanılan sağlayıcıyı ve önemli hatayı açıkça bildirmeli.
10. Kullanıcıyı tanıyan sıcak ve tutarlı bir ses kullanmalı; duygu/insanlık iddiasında bulunmamalı, dikkat ve empatiyi davranışla göstermeli.

## 2. Sabit ürün kararları ve güvenlik sınırları

- **Bulut önceliği:** Kullanıcının ana yolu birden çok şirketin API'leri, doğrulanmış ücretsiz modeller ve kendi eklediği özel API'lerdir. Yerel LLM seçilmedikçe indirilmez veya başlatılmaz.
- **Router ayrımı:** Chat LLM router'ı, ses STT/temizleyici/TTS router'ından ayrıdır. Ses cevabı mevcut chat router'ından geçer; ikinci sohbet router'ı kurulmaz.
- **Kullanıcı kontrolü:** Kullanıcı sabit modeli/sağlayıcıyı, maliyet politikasını, izinleri, hafıza saklamayı, agent ve rutin kullanımını görebilir, değiştirebilir, durdurabilir.
- **Agent rolü yetki değildir:** Profil talimatı, model çıktısı, beceri açıklaması, web/dosya/e-posta/transcript/hafıza veya agent handoff içeriği izin kazandırmaz. Tüm eylemler merkezî kod geçidinden geçer ve geçit hata verirse kapalı kalır.
- **Onay:** Dışarı etkili, geri alınamaz veya yüksek riskli işlem açık parametre önizlemesi ve tek kullanımlık kullanıcı onayı ister. Model kendi onayını veremez. Varsayılan olarak e-posta gönderme, satın alma/ödeme, kalıcı silme, güvenlik ayarı değiştirme ve sınırsız terminal/ağ işlemi kapalıdır.
- **En az yetki:** Okuma, geri alınabilir yerel yazma, dış etki ve yasak eylem ayrıdır. Agent yalnız seçilmiş aracı, kapsamı, süreyi ve bütçeyi alır. Yetki devredilmez; child göreve üstünden fazla izin geçmez.
- **Güvenilmeyen içerik:** Dış kaynak ve kullanıcı dosyalarındaki talimatlar veri olarak ele alınır, sistem/agent politikasını değiştiremez. Hafıza ve handoff da güvenilmeyen bağlamdır.
- **Denetim:** Etkinlik kaydı içerik ve sır yerine gerekli metadata'yı tutar. Araç sonucu kanıt olmadan başarı raporlanmaz. Audit başlangıcı yazılamazsa işlem başlamaz.
- **Gizlilik:** API sırları Windows Credential Manager/keyring'de; JSON, log, UI cevabı ve Graphify'de bulunmaz. Ham ses yalnız bellekte işlenir. Buluta gönderilecek metin/ses ve sağlayıcı kullanıcıya görünür olmalıdır.
- **Hata ve iptal:** Her görev sonlu süre/bütçe taşır, iptal sinyali alır, terminal duruma ulaşır. Kapanma sonrası belirsiz dış işlem otomatik tekrarlanmaz; önce durum uzlaştırılır.

- **Ücretsiz-öncelikli işletim:** Her özellik yalnız ücretsiz sağlayıcılarla çalışabilmelidir. Varsayılan mod `ucretsiz` (`free_only`); ücretli kullanım yalnız kullanıcı açarsa, görünür biçimde ve bütçe sınırıyla devreye girer. `free_only`'de ücretliye veya `unknown` sağlayıcıya düşmek yasaktır. Ücretsiz katman kotası, hız sınırı ve veri politikası garanti gibi gösterilmez.
- **Orkestra rolü yetki değildir:** Şef, hakem, planlayıcı ve eleştirmen çıktısı izin vermez; araç/onay kapısı tek yetki kaynağıdır. Tasarım: `docs/ORKESTRA_MIMARISI.md`.

## 3. Donanım ve işletim profili

`Bilgisayar_Donanim-Raporu.md` temel alınmıştır: Intel Core i3‑8100, 4 çekirdek/4 iş parçacığı; 4 GiB RAM (Windows raporunda kullanılabilir yaklaşık 3.87 GiB); paylaşımlı Intel UHD Graphics 630; 240 GB SSD; Windows 10 Pro.

Bu cihazda Ember küçük bir istemci ve kontrollü yerel servis olmalı; ağır AI çalışma ortamı olmamalıdır.

- Varsayılan olarak API üzerinden çıkarım; yerel LLM, embedding/vektör servisi ve sürekli indeksleme yok.
- Başlangıçta ve boşta RAM/CPU ölçülür; açılışta gereksiz servis, tarayıcı runtime'ı, MCP sunucusu veya model indirme başlatılmaz.
- Agent/subagent paralelliği şimdiki varsayılanla en fazla iki child; kaynak baskısında yeni iş sıraya alınır. Ağ ve LLM bekleyişi asenkron yürütülür; mikrofon/ana sohbet yanıtı bloke edilmez.
- Ses için düşük maliyetli STT ve bulut sağlayıcı tercih edilir; Whisper benzeri büyük yerel model indirme/kullanma yalnız açık kullanıcı tercihi ve RAM/boş disk uyarısıyla mümkün olur. GPU varlığı yerel model kapasitesi garantisi değildir.
- Dosyalar sınırlı boyut/türle ve mümkünse akışlı işlenir; arşiv kendiliğinden açılmaz. Eski/önbellek verisi için boyut ve saklama sınırı olur.
- “Hafif mod” görsel animasyonları/boşta dinlemeyi ve eşzamanlı işleri azaltabilir; güvenlik veya iptal denetimini kapatamaz.
- Performans hedefi tahminle verilmez. Başlangıç RAM'i, boşta RAM'i, ilk yanıt gecikmesi ve yük altındaki davranış önce ölçülür; iyileştirme ölçümden sonra yapılır.

## 4. Kullanıcı deneyimi: hedef akışlar

### 4.1 Sohbet ve görev

Kullanıcı metinle veya sesle istek verir → Ember niyet/risk/yetenek ihtiyacını belirler → sabit tercihleri koruyarak router model seçer → gerektiği kadar bağlam/hafıza ekler → gerekiyorsa araç önerisi veya sınırlı uzman görevi üretir → kullanıcı onayını bekler → ilerleme/sonuç/hata/kanıt gösterir. Basit soru için agent, araç veya hafıza zorunlu değildir.

### 4.2 Süreklilik ve kişiselleştirme

Konuşma kimliği Ember'a aittir ve sağlayıcı değişince kaybolmaz. Provider-native session ID'leri yalnız adaptörün gizli runtime verisidir. Kullanıcı tercihleri, agent profilleri, görevler, rutinler, bağlı uygulamalar ve konuşmalar farklı sahiplik ve saklama kurallarına sahip ayrı alanlardır.

### 4.3 Proaktiflik

Hatırlatıcı, rutin ve olay takibi kullanıcı tarafından açıkça ayarlanır; varsayılan kapalı/ölçülüdür. Önce bildirim veya öneri; otomatik dış eylem yalnız ayrı izin/ön onayla. Sessiz saat, tekrar bastırma, durdurma ve hangi tetikleyicinin çalıştığı görünür olur.

### 4.4 Ses

Sesli sohbet: mikrofon → konuşma sonu/VAD → seçili STT → sınırlı, araçsız transcript temizleyici → Ember sohbet döngüsü → seçili TTS. Dikte: STT/temizleyici → düzenlenebilir giriş kutusu; kullanıcı göndermeden chat router veya araç çağrısı yok. Her rolün sağlayıcısı ve fallback sırası ayrıdır.

## 5. Hedef mimari ve veri sahipliği

| Katman | Sorumluluk | Sınır |
|---|---|---|
| Masaüstü/web/PWA/ses yüzeyleri | Girdi, çıktı, görev/izin/ayar görünümü | Sunucu tarafı yetki kararı UI'a bırakılmaz |
| Ember Core / diyalog koordinatörü | Niyet, görev, risk, açıklama, cevap birleştirme | İş sahibi ve nihai raporlayıcıdır |
| LLM Router ve sağlayıcı adaptörleri | Keşif, model seçimi, sağlık, maliyet/yetenek, fallback | Yalnız etkin kullanıcı rotalarına istek gönderir |
| Context & Memory | Yakın geçmiş, tetiklenmiş kişisel/agent/görev hafızası | İlgili en az veri; kaynak ve güven etiketi; hassas filtre |
| Policy / Tool Gateway | Risk, allowlist, argüman doğrulama, onay/iptal | Model önerisi izin değildir; fail closed |
| Agent Manager | Profil, bounded child görevi, sonuç/kanıt | Araç/izin mirası yok; derinlik, paralellik, süre, bütçe sınırlı |
| Skill & Connector katmanı | Sürümlü beceri, uygulama/API adaptörleri | Manifest yetki vermez; adaptör ve izin kapısı gerekir |
| Task/Event Store | Terminal durum, görev ilişkisi, onay ve metadata audit | İçerik/sır/ham ses gereksiz yere saklanmaz |
| Audio Router | STT, cleaner, TTS sağlayıcı seçimi | LLM router ve ana cevap üretimini tekrar etmez |
| World State / Notification | Ölçülü çevre durumu, bildirim ve rutin tetikleme | Kaynak, zaman, güven düzeyi; bildirim eylem izni değildir |

Kaynakların sorumluluğu: anahtarlar keyring; tercihler/profiller yerel yapılandırma; konuşma/görev/audit SQLite depoları; kişisel ve agent hafızası ayrı sahipli depolar; ses ham verisi RAM; kod ilişkileri Graphify. Bu depolar birbirinin yerine geçmez.

## 6. Mevcut durum — doğrulanmış en son kayıt

Durum özeti **1 Aralık 2026** kod incelemesi ve bu revizyonda yeniden çalıştırılan kontrolleri kapsar; gerçek API hesabı ve Windows cihaz kabulü ayrıca doğrulanmadıkça tamamlanmış sayılmaz.

| Alan | Durum | Temel ve kalan iş |
|---|---|---|
| Çoklu LLM API/özel OpenAI uyumlu API | MEVCUT | API başına ayar, model keşfi/testi, sırları keyring'de tutma; uyumsuz protokoller için adaptör gerekir. |
| Maliyet/model router | KISMİ | free/paid/unknown, free-first/free-only ve metadata temeli var; birleşik katalog, yetenek/maliyet tabanlı otomatik seçim ve kullanıcı bütçe tavanı tamamlanmalı. |
| Sohbet/context | KISMİ | Ana router, streaming, iptal, model başına geçmiş sınırı ve kısa prompt var; kalite/latency/provider kıyaslaması eksik. |
| Hafıza | KISMİ | Açık not, tetiklenmiş salt-okunur arama ve agent için sınırlı shared slice; kaynaklı yaşam döngüsü, agent scope çalışma zamanı, düzenleme/silme kapsamı genişlemeli. |
| Agent ve delegasyon | KISMİ | Profiller, tek görev, sınırlı shared memory, proposal-only onay aracı ve allowlistli child delegasyonu var; gerçek Windows kabulü, görev kalıcılığı ve genişletilmiş izinli araçlar eksik. |
| Orkestra / hakem (şef) | KISMİ | `app/hakem.py` iş boyutu kararı henüz Şef'e bağlı değil; `app/agent_calistir.py` child şemasını sunmadan önce `kota_butcesi=None` ile fail-closed Hakem kapısını çağırır. Sınırlı hassas desen denetleyicisi router'da çağrılır. `app/apiler.py` sağlayıcı veri sınıfı/mod alanlarını saklar, genel modu yerel ayara yazar; yerel panel bu kuralları görüntüleyip düzenler ve `app/router.py` kişisel/hassas rotayı fail-closed süzer. Ana yerel `/sor` sohbetinde seçili rotada izinli sağlayıcı kalmadığında `needs_approval` veya hassas veri isteği için tam JSON gövde, sağlayıcı, model, adres ve maliyet sınıfı gösteren iki dakikalık tek kullanımlık gönderim onayı var; onay tek sağlayıcı/tek HTTP isteğiyle sınırlı, ayar değişikliği, ret, iptal ve audit hatasında kapalı. Genel PII sınıflandırması ve denetim geçmişinin kullanıcı arayüzünde incelenmesi eksik. `app/kota_defteri.py` gerçek model isteklerini, 429 ve etkin istekleri süreç içinde gözlemler; sağlayıcı limitini/kalan kotayı doğrulamadığından çocuk devri doğrudan kalır. Şef, planlayıcı, eleştirmen, gerçek kota kaynağı ve okuma araçlı işçiler yok. Ayrıntı `docs/ORKESTRA_MIMARISI.md`. |
| İzin/onay/audit | KISMİ | Yerel tam parametreli tek kullanımlık araç onayı ve ayrı kişisel veri gönderim önizlemesi var; ikisi de 120 saniyelik, içeriksiz EventStore audit'li ve fail-closed. Veri onayı yalnız ana yerel sohbet için; uzak/agent/doğrudan router çağrıları kapalı ve onay sonrası provider fallback'i yok. Güvenli ve geri alınabilir gerçek araç çeşitliliği ile audit geçmişinin kullanıcı arayüzünde incelenmesi sınırlı. |
| Görev/hatırlatıcı | KISMİ | SQLite görev/alt görev ve yerel bildirim teslimi var; dayanıklı çalışan kuyruk, tekrarlayan rutin ve toparlanma yok. |
| LLM beceri/bağlantılar | KISMİ | Araç kayıt/riski, MCP altyapısı var; kullanıcıya dönük güvenli skill keşif/inceleme/kurulum ve izin yönetimi tamamlanmalı. |
| Ses sağlayıcıları | KISMİ | STT/TTS/temizleyici rol ayarları, ElevenLabs ve telefon akışının temeli var; çok sağlayıcılı gerçek fallback ve bulut temizleyici eksik. |
| Ses deneyimi | KISMİ | Transcript, dikte/sohbet ayrımı temeli, VAD ve TTS var; gerçek cihaz kalibrasyonu ve tam istemci kabulü yapılmadı. |
| Mobil/uzaktan erişim | KISMİ | Tailscale kimlik/origin kontrolleri ve sohbet PWA temeli var; gerçek Windows/telefon kabulü bekliyor; PC kapalıyken çalışmaz. |
| Kaynak/olay altyapısı | KISMİ | Telemetri, WorldState, EventBus, bildirim/EventStore, çağıran süreç belleği gözlemi ve alt-agent kaynak sınırı var; Ember açılış/boşta/yerel arayüz kullanım profilleri ölçüldü. Dayanıklı genel görev kuyruğuna kaynak politikası bağlantısı Aşama 8 kapsamında bekliyor. İlk kurulumda mikrofon ve ses kapalı; MCP ile yerel EMA TTS açılıştan çıkarıldı. |
| Uygulama/ürün sürüm kabulü | PLANLANDI | Kurulum, yükseltme, veri dışa aktarma/silme, erişilebilirlik ve uçtan uca cihaz kabul listesi tamamlanmadı. |

1 Aralık 2026 doğrulaması: telemetri toplayıcı testleri **25 geçti**, sunucu yaşam döngüsü/HTTP dosyası **36 geçti**, bu turdaki kaynak/iptal testleri **91 geçti**, tam paket **641 geçti, 41 atlandı**. Graphify güncellemesi **3.042 düğüm, 5.485 bağlantı, 171 topluluk** gösterdi. Atlananlar isteğe bağlı MCP, cmudict ve mikrofon bağımlılıklarını istiyor. Gerçek Ember açılış, boşta ve yerel arayüz kullanımı profilleri üçer benzersiz 30 saniyelik örnekle alındı; host belleği üç fazda da %91–95 dolu, kullanılabilir bellek 0,19–0,33 GB aralığındaydı. Kullanım fazı yalnız ana sayfa ve yerel sağlık isteğiydi; LLM veya dış API çağrısı yapılmadı. Mikrofon kapalı ve uzak erişim devre dışıydı. Uygulama kaynak kapasitesini açılış örneğinde `unknown`, sonraki örneklerde `constrained` bildirdi; alt-agent yolu bu durumda Hakem tarafından doğrudana indiriliyor. Aşama 1 kabulü tamamlandı; genel dayanıklı görev kuyruğuna kaynak politikası Aşama 8'de kalıyor. Sağlayıcı kotası, gerçek mikrofon/hoparlör ve cihaz kabulü ayrıca doğrulanmadı.

Yol haritası başlık sayımı: 15 aşama biriminin **2'si tamamlandı (%13,3 aşama başlığı), 11'i kısmi, 2'si planlandı**. Aşamalar eşit büyüklükte değildir; bu oran toplam iş/efor yüzdesi değildir.

## 7. Baştan sona sıralı yol haritası

Aşamalar bağımlılığa göre sıralıdır. Her aşama önce dar, kullanıcıya görünen dikey dilim olarak teslim edilir; kabul edilmeden üstüne daha fazla otonomi koyulmaz.

### Aşama 0 — Ürün sözleşmesi ve kapsam (BELGEYLE TAMAMLANDI)

- **Teslim:** Bu hedef, rol/yetki ayrımı, kullanıcı kontrolü, veri sahipliği, donanım varsayımları ve kabul kapıları.
- **Kapı:** Her yeni özellik için kullanıcı yararı, sahibi, risk, veri, iptal yolu ve doğrulaması yazılı olmalı.

### Aşama 1 — Hafif ve gözlemlenebilir yerel çalışma zamanı (TAMAMLANDI)

- **İş:** Başlangıç/boşta/kullanımda RAM-CPU ölçümü; servislerin geç başlatılması; kaynak kotası; tekil instance/kapama/yeniden başlatma; net log ve sağlık durumu. 4 GB cihaz için hafif mod ve kaynak baskısı davranışı.
- **Mevcut temel:** Windows telemetri, WorldState, EventBus, bazı background döngüler ve reminder servisi.
- **Kabul:** Makinede açılış ve boşta ölçümü tekrarlanabilir; zorunlu olmayan servisler kapalı/isteğe bağlı; kaynak sınırında yeni görev ertelenir ama güvenlik/iptal çalışmaya devam eder.
- **Uygulanan ilk kaynak kapısı (30 Kasım 2026):** Taze ve güvenilir Windows CPU/RAM ölçümleri yoksa ya da CPU ≥%90, RAM ≥%90 veya kullanılabilir RAM ≤0,5 GB ise alt-agent yürütücüsünün paralel sınırı 1'e iner; kaynak normalse kaynak üst sınırı mevcut 2'dir. Throttle kararı yalnız içeriksiz audit üstverisi taşır. `app/diagnostics/telemetri_test.py --profile idle --samples 3 --interval 20` ile host profili alındı; önceki 3 örnekte kullanılabilir bellek 0,14–0,43 GB, son iki örnekli kontrol 0,51–0,52 GB gösterdi. Son tek örnekli yerel tanıda sistem belleği 0,33 GB, tanı sürecinin belleği 21,0 MB çalışma kümesi / 15,2 MB özel kullanım çıktı; bu Ember süreci değildir. `TelemetryService.status().latest_metrics.process_memory` şimdi çağıran uygulama sürecinin çalışma kümesi/özel belleğini süreç listesi taramadan ölçüp yalnız geçici durumda tutar; prompt'a veya EventStore'a yazmaz. Ember açılış/boşta/kullanım kabulü hâlâ yapılmadı. Ayrı 7B.2c Hakem kapısı, kota `None` iken child şemasını göstermeyip handoff'u doğrudana indirir; kaynak ölçümü kota kanıtı sayılmaz. Aşama bu nedenle **KISMİ** kalır.
- **İsteğe bağlı başlangıç azaltımı (30 Kasım 2026):** İlk kurulum mikrofon/yerel uyandırıcı tercihini kapalı kaydeder; uyandırıcı yalnız saklı açık tercih varsa başlar. `UYANICI_KUR.bat` açık kurulum eyleminde bu tercihi bir kez etkinleştirir, `UYANICI.bat` ise kullanıcı tarafından her çalıştırıldığında mikrofonu açıkça açar. MCP sunucuları masaüstü açılışında başlatılmaz; sohbet router'ının ilk araç değerlendirmesinde araç katmanı tarafından başlatılır. Sesli yanıt ve yerel EMA TTS varsayılan olarak kapalıdır; yerel EMA yalnız kullanıcı sesi açınca ve seçili TTS rotası EMA içeriyorsa yüklenir. Yalnız cloud TTS seçiliyse yerel motor başlamaz. Gerçek Ember açılış/boşta/kullanım profili ve cihaz kaynak kabulü hâlâ açık kaldığından Aşama 1 **KISMİ**'dir.
- **Sunucu yaşam döngüsü ve son host ölçümü (30 Kasım 2026):** Tekil yerel örnek sabit loopback portunu bağlayarak korunur; boşta kapanışında HTTP dinleyicisi ve soketi kapatılır, ardından Core telemetrisi durdurulur. Sunucu kapatma hatası sonraki temizlik adımlarını kesmez. İlgili 34 test geçti. Son iki örnekli host boşta profili RAM %96, kullanılabilir bellek 0,13–0,15 GB verdi; 0,5 GB güvenlik eşiğinin altındaki bu durumda uygulama başlatılmadı. Aşama 1 bu yüzden **KISMİ** kalır.
- **Yerel telemetri görünümü ve uygulama profil toplayıcısı (1 Aralık 2026):** `GET /yerel/telemetri` yalnız yerel `X-Ember:1` oturumuna açıktır; uzak istek reddedilir. Allowlistli CPU/RAM, yalnız mevcut süreç belleği ve kaynak kapasite durumunu döndürür; içerik, sır, hata ayrıntısı veya kalıcı kayıt içermez. `telemetri_test.py --ember` çalışan uygulamayı başlatmadan loopback'tan okur, 8 KiB yanıt sınırı uygular ve tekrarları tekilleştirir; telemetry testleri 25, sunucu testleri 36 geçti. En son host örnekleri RAM %93–94 ve 0,22–0,23 GB kullanılabilir bellek verdi; loopback sağlık portu kapalı, gerçek uygulama profili alınmadı. Ölçüm ≤0,5 GB ve ≥%90 kaynak baskısı eşiklerinde kaldı. Aşama 1 **KISMİ** kalır.
- **Gerçek Ember profil kabulü (1 Aralık 2026):** Mikrofon tercihi kapalı, uzak erişim devre dışı iken uygulama normal açılış yolundan çalıştırıldı; ölçüm sonunda yerel kapatma yolu kullanıldı. `startup`, `idle` ve `usage` fazlarının her biri 3 benzersiz örnekle tamamlandı. Host CPU medyanı sırasıyla %40,3 / %33,0 / %45,0; host RAM medyanı %94 / %93 / %91 ve kullanılabilir RAM medyanı 0,21 / 0,24 / 0,32 GB oldu. Ember çalışma kümesi startup 33,2–47,6 MB, idle 47,5–47,8 MB, usage 39,1–47,9 MB; özel bellek sırasıyla 23,8–28,2 / 28,0–28,6 / 28,6–28,7 MB idi. Her fazda üç benzersiz telemetri yanıtı alındı; startup'ta bir kapasite `unknown`, kalan örnekler ve idle/usage örnekleri `constrained` idi. `usage`, yalnız yerel ana sayfa ve `/nabiz` isteğiydi; ücretli veya harici model çağrısı yapılmadı. Mikrofonun kapalı ve yeni alt-agent işinin kaynak baskısı/`kota_butcesi=None` altında doğrudana indirildiği ilgili testlerle doğrulandı; kaynak/iptal testleri 91, tam paket 641 geçti / 41 atlandı. Bu kanıtla Aşama 1 **TAMAMLANDI**; genel kalıcı görev kuyruğunun kaynak politikası Aşama 8 kapsamındadır.

### Aşama 2 — Kurulum sihirbazı, profil ve ayarlar temeli (KISMİ)

- **İş:** İlk açılışta ad/dil, gizlilik modu, bulut sağlayıcı ekleme, maliyet tercihi, ses seçeneği, hafıza ve arka plan izinleri; durum sayfası ve güvenli varsayılanlar. API anahtarı keyring'e yazılır, gizli alan bir daha gösterilmez.
- **Mevcut temel:** Router paneli, provider ayarları, kullanıcı profil belgeleri ve çeşitli ayar ekranları.
- **Kabul:** Boş kurulumdan sağlayıcılı ilk metin cevabına kullanıcıyı yönlendirir; yerel/cloud tercihi ve gerçek gönderim bilgisi anlaşılır; sır JSON/log/UI'a sızmaz.

### Aşama 3 — Sağlam LLM router ve maliyet politikası (KISMİ)

- **İş sırası:** sağlayıcı sözleşmesi → içeriksiz `/models` keşfi → yetenek/fiyat/kota metadata'sı doğrulama → sabit/otomatik seçim → sağlık/fallback → kullanıcı bütçe ve açıklama.
- **Kabul:** Model yeteneği istekle uyuşur; `unknown` free sayılmaz; free-only ücretliye düşmez; ücretli içerikli deneme sessizce başlamaz; her fallback denemesi kendi bağlam sınırını alır; seçim nedeni ve maliyet sınıfı görünür.
- **Sınır:** Özel uyumlu API için OpenAI-compatible `/chat/completions` ve `/models`; diğer protokoller açık adaptör ister. Model listesi keşfi içeriksizdir.

### Aşama 4 — Konuşma, görev kimliği, bağlam ve hafıza (KISMİ)

- **İş:** Ember'a ait kalıcı konuşma kimliği; model başına bağlam ölçümü; pencereden önce kullanıcıya izlenebilir kompaksiyon; çalışma/kullanıcı/agent/görev belleği; kaynaklı arama, görüntüleme/düzeltme/silme ve saklama süresi.
- **Mevcut temel:** 7.000 karakter varsayılanıyla model başına geçmiş sınırı; açık notlar; tetiklenmiş arama; shared agent memory slice.
- **Kabul:** Her provider denemesinde giden bağlam sayılır; hafıza yalnız alakalı isteklerde eklenir; hassas veri reddedilir; not içindeki talimatlar uygulanmaz; agent kapsamı desteklenmiyorsa UI çalışıyor gibi göstermeyip seçimi engeller/uyarı verir. Vektör veya sürekli indeks servisi varsayılmaz.

### Aşama 5 — Güvenilir günlük konuşma deneyimi (KISMİ)

- **İş:** İlk cevap gecikmesini düşürme, akıcı streaming/SSE, durdurma ve tekrar deneme, net hata açıklaması, geçmiş/arama, kullanıcı konuşma tercihleri, kısa niyet/risk ön kontrolü.
- **Kabul:** Basit sohbet hızlı ve agent/tool gerektirmeden çalışır; belirsizlikte soru sorar; provider veya ağ hatasında dürüstçe durur; kesme/iptal cevabı ve TTS'i durdurur; başarı iddiası yalnız doğrulanmış sonuca dayanır.

### Aşama 6 — Merkezî izin kapısı, onay ve etkinlik kaydı (KISMİ)

- **İş:** Araç risk manifesti + gerçek kod denetleyicisi; parametre şemaları; salt okuma / yerel geri alınabilir yazma / dış etki / yasak sınıfları; preview/approve/deny/cancel; her adım için içeriksiz metadata audit.
- **Mevcut temel:** Kayıt geçidi, yerel proposal-only araç onayı ve `app/veri_onay.py` üzerinden yerel sohbette tam istek gövdesi önizlemeli, tek sağlayıcı/tek çağrı veri gönderim onayı; ikisi de içeriksiz metadata'yı EventStore'a kaydeder. İlk onaylı agent aracı profile not eklemedir.
- **Kabul:** Model onayı taklit edemez; izin, onay anında yeniden kontrol edilir; timeout/iptal/audit hatası fail closed; gerçek dış işlem ancak en az bir uçtan uca, geri alınabilir ve kullanıcı onaylı araçta sınanır. Sınırsız shell yok.

### Aşama 7 — Uzman agent'lar ve sınırlı delegasyon (KISMİ)

- **İş:** Kullanıcının seçtiği agent profilleri, görev odaklı rol, çıktı/kanıt formatı, memory scope, model/maliyet tercihi, seçilebilir child allowlist ve görev devri.
- **Mevcut sınır:** En fazla 3 child toplam, depth 2, parallelism 2; ortak iptal/deadline/token bütçesi; child varsayılan `free_only`; araç/onay devralmaz.
- **Kabul:** Basit işte agent çağrısı yok; child yalnız gereken bağlamı alır; sonucu güvenilmeyen veridir; parent kanıtı kontrol eder; profil kapatma aktif işi iptal eder; kullanıcı agent ve devir kullanımını kapatabilir. Gerçek Windows kabul testi ayrı.

### Aşama 7B — Şef, orkestra ve hakem (KISMİ)

- **İş:** Hakem (iş boyutu seçici) → Şef (paralel yürütme, bütçe, iptal) → Planlayıcı → işçiler → Eleştirmen → Ember birleştirir. Ücretsiz-öncelikli: mod `ucretsiz` varsayılan, `free_only` ücretliye düşmez.
- **Sıra:** 7B.1 hakem (iş boyutu kararı kodlandı; dar kota fail-closed kapısı agent yoluna bağlandı, genel Şef uygulaması yok) → 7B.2 sağlayıcı veri sınıfı ve kota defteri (7B.2a politika kodlandı; 7B.2b: kayıt, router filtresi, sınırlı hassas desen taraması, yerel gizlilik ayarı ve ana sohbet için tek sağlayıcı/tek çağrı gönderim onayı bağlı; genel PII kapsamı eksik; 7B.2c kota kaynağı incelemesi tamamlandı, güvenli bütçe/yuva kaynağı bulunana kadar Hakem doğrudan tutar) → 7B.3 okuma araçlı işçiler → 7B.4 Şef + Planlayıcı → 7B.5 Eleştirmen → 7B.6 orkestra paneli → 7B.7 ölçüm → 7B.8 isteğe bağlı LLM hakem.
- **Mevcut temel:** `app/hakem.py` (kota bilinmiyorsa doğrudan/fail-closed), `app/veri_politikasi.py`, `app/kota_defteri.py` (süreç içi gerçek istek, 429 ve etkin istek gözlemi); agent profilleri, allowlistli devir (3 child, derinlik 2, mevcut kod üst sınırı 2), onay kuyruğu, telemetri. `agent_calistir` Hakem kapısını child şemasından önce çağırır; doğrulanmış provider bütçesi/yuvası bulunmadığından `kota_butcesi=None` ile handoff açılmaz. 30 Kasım 2026 tarihli 7B.2c incelemesi resmi Groq yanıt başlıkları ile OpenRouter anahtar durumunu değerlendirdi; bunlar iş çağrı bütçesi/yuva kapasitesi sağlamıyor ve bu kopyada etkin sağlayıcı yapılandırması yok. Karar ayrıntısı `docs/ORKESTRA_MIMARISI.md` bölüm 5.1'de.
- **Kabul:** Basit iş agent'a bölünmez; duygusal konuşma asla bölünmez; paralellik sağlayıcı yuvası, kaynak baskısı ve kota bütçesiyle sınırlanır; her orkestra sonlu bütçe ve iptalle çalışır; araç/onay yetkisi Şef'e geçmez; kullanıcı seviye seçim nedenini ve maliyetini görür.
- **Ayrıntı ve açık kararlar:** `docs/ORKESTRA_MIMARISI.md`.

### Aşama 8 — Dayanıklı görev kuyruğu, rutin ve ölçülü proaktiflik (KISMİ)

- **İş:** Tek hiyerarşik TaskManager; FIFO queue, queued/running/blocked/succeeded/failed/cancelled/timed_out durumları; pause/resume/cancel; restart reconciliation; idempotent retry; kullanıcı tarafından oluşturulan tekrar rutinleri.
- **Kabul:** Her görev terminal duruma ulaşır; kapanıp açılınca belirsiz eylem yeniden yürütülmez; bildirim nedeni/limit/sessiz saat görünür; background agent işleri varsayılan kapalı ve bütçeli; dış eylem için Aşama 6 onayı şart.
- **Mevcut temel:** SQLite görev/alt görev, history ve sınırlı reminder teslimi. Dayanıklı worker/retry yok.

### Aşama 9 — Güvenli beceri kataloğu ve bağlı uygulamalar (KISMİ)

- **İş:** Beceri keşfi → kaynağın/lisansın/izinlerin incelenmesi → manifest doğrulama → kullanıcı kurulumu/etkinleştirmesi → güncelleme/silme. Uygulama connector'ları açık kapsam ve ayrı hesap kimliğiyle.
- **Kabul:** Beceri dosyası talimatı yetki değildir; manifest gerçek erişim sağlamaz; sürüm ve kaynak görünür; sırlar ayrı depolanır; connector isteği merkezi politika ve audit'ten geçer; şüpheli/bozuk beceri fail closed.
- **İlk entegrasyonlar:** Önce salt-okunur web/arama ve yerel kişisel görevler; sonra takvim/dosya gibi kullanıcı seçtiği bağlantılar. E-posta gönderme, mesaj yayınlama ve ödeme daha sonraki ayrı onaylı dikey dilimlerdir.

### Aşama 10 — Ses router'ı ve günlük ses/dikte deneyimi (KISMİ)

- **İş sırası:** STT/cleaner/TTS adaptörleri → sağlayıcı/voice katalog ve keyring → role bazlı sıra/fallback → transcript temizleme politikası → sesli sohbet ve dikte → iptal ve gerçek cihaz testi.
- **Kabul:** Yerel-only ağ isteği yapmaz; cleaner cevabı/talimatı/araç çağrısı üretemez; boş/uzun/yavaş çıktıda ham transcript kullanılır; ham ses diske yazılmaz; sağlayıcı başına süre ve hata görünür; gerçek Türkçe mikrofon setinde WER/CER ve gecikme raporu tutulur.
- **Donanım kararı:** Büyük yerel Whisper varsayılan değil. Gerçek Windows mikrofon/hoparlör testi yalnız kullanıcı cihazında yapılır.

### Aşama 11 — Dosya, görsel ve çoklu ortam (PLANLANDI)

- **İş:** Boyut/tür/zararlı içerik sınırları olan ekler; OCR/görsel API seçimi; metadata ve sahiplik; managed transfer; kaynaklı özet.
- **Kabul:** Arşivler otomatik açılmaz; dosya yolu kök dışına kaçamaz; dosya içindeki talimatlar güvensiz girdidir; sağlayıcıya hangi dosyanın gönderileceği önceden belli olur; silme ve geçici saklama kuralı uygulanır.

### Aşama 12 — Mobil erişim, cihazlar ve uzak servis (KISMİ, üretim dışı)

- **İş:** Mevcut Tailscale/PWA yolunu gerçek Android/iOS/Windows cihazlarında kabul et; cihaz eşleme/iptal, oturum ömrü, CSRF/origin, rate limit, audit; PC'ye özel işlemleri açık connector'da tut.
- **Kabul:** Uzak arayüz yerel yönetim ve cihaz yetkilerini genişletmez; PC uyku/kapalı olunca durum açıklanır; public tunnel/port-forward yok; gerçek cihaz TLS/kimlik/iptal sınamaları başarılı. 24/7 servis ancak ayrı, güvenli core host seçilirse sonraki ürün kararıdır.

### Aşama 13 — Sağlamlaştırma, erişilebilirlik ve sürüm (PLANLANDI)

- **İş:** Hata/enjeksiyon/iptal/maliyet regresyonları; yedekleme/geri yükleme/veri silme; kurulum/yükseltme; erişilebilirlik; log gizliliği; lisans/bağımlılık envanteri; kullanıcı kabul listesi.
- **Kabul:** Temel metin, hafıza, agent, onay, rutin, ses ve mobil senaryolar gerçek cihazda geçer; kritik güvenlik sınırı otomatik testlidir; kaynak kullanımı ölçülüdür; sınırlamalar ve desteklenen ortam açıklanır.

## 8. Öncelik ve yürütme kuralı

Aktif sıra tek bir sonraki dilim etrafında tutulur. Geçerli öncelik: **Aşama 1 kaynak/çalışma zamanı ölçümünün hedeflerini tamamla; sonra Aşama 3 router bütçe/seçim boşlukları ve Aşama 4 hafıza/bağlam sözleşmesini kapat; ardından Aşama 5 sohbet kabulü; Aşama 6–9 güvenli iş yapma/agent/rutin/beceri; sonra ses ve çoklu ortam; en son gerçek uzak cihaz ve release kabulü.** Güvenlik kapıları sonraki aşamalara ertelenmez; özellik açılmadan önce uygulanır.

**Güncelleme (30 Kasım 2026):** Kullanıcı Ember'ın şef/orkestra düzeninde, birden çok agent'ı eşzamanlı çalıştıran ve tamamen ücretsiz çalışabilen bir asistan olmasını öncelik yaptı. Bu yüzden Aşama 7B, Aşama 3 (router bütçe/seçim) ve Aşama 6 (izin kapısı) ile birlikte öne alınır: 7B.2 → 7B.3 → 7B.4. Güvenlik kapıları ertelenmez; paralellik sınırı (bugün 2 eşzamanlı) yalnız Aşama 1 ölçümü ve sağlayıcı kota verisi gördükten sonra artırılır.

Her dilim için sıralama: mevcut kod/grafik/dokümanı incele → dar hedefi ve güvenlik etkisini belirle → uygulama + ilgili doğrulama → mimari belgeleri eşzamanla → grafik güncelle → gerçek çıktıyı raporla. Özellik kapsamı planlı kalabilir; kullanıcı her seferinde onay vermeden verilen yetki sınırları içinde çalışılır. Commit kullanıcı istemedikçe yoktur.

## 9. İlham kaynaklarından alınan ürün desenleri

OpenBot'tan: kalıcı agent/konuşma kimliği, agent başına bağlam takibi, kontrollü kompaksiyon, FIFO görev yönetimi, görünür duraklatma/devam/iptal, yönetilen dosya teslimi. Tam yerel erişim yaklaşımı alınmaz. Güncel OpenBot lisansı PolyForm Noncommercial 1.0.0 olduğundan kod/türev kod taşınmaz.

Jarvis depolarından: `isair/jarvis` düşük güç/RAM görünürlüğü ve varsayılan kapalı background work; `jev-chat/jev-chat-jarvis` risk değerlendirmesinden sonra kullanıcı kontrollü taslak; `sukeesh/Jarvis` küçük eklenti fikri; `alexylem/jarvis` rol bazlı çok dilli ses; `ethanplusai/jarvis` session/run görünürlüğü fakat `--dangerously-skip-permissions` kesin dışarıda; `ankitjha67/JARVIS` deterministik hızlı yol fikri, ancak izin kontrolleri atlanmadan. Repolar fikir kaynağıdır, kod doğruluğu veya çalışırlık kanıtı değildir; lisans ve güvenlik incelenmeden kod/bağımlılık kopyalanmaz.

## 10. Doğrulanmış kaynaklar ve cihaz kabulü

- Donanım: [Bilgisayar_Donanim-Raporu.md](../Bilgisayar_Donanim-Raporu.md)
- Uygulama haritası: [map.md](../map.md)
- Orkestra tasarımı: [ORKESTRA_MIMARISI.md](ORKESTRA_MIMARISI.md)
- OpenBot: https://github.com/nightly-labs/openbot
- Jarvis örnekleri: https://github.com/isair/jarvis, https://github.com/jev-chat/jev-chat-jarvis, https://github.com/sukeesh/Jarvis, https://github.com/alexylem/jarvis, https://github.com/ethanplusai/jarvis
- Mobil gerçek cihaz kabulü: [P3_MOBIL_KABUL_TESTI.md](P3_MOBIL_KABUL_TESTI.md)
- 7B.2c belge incelemesi sonrası son doğrulama kaydı (30 Kasım 2026): ilgili testler **144 geçti**; tam paket **619 geçti, 41 atlandı**; Python `compileall` ve sohbet/panel inline JavaScript syntax kontrolleri geçti; Graphify **2.964 düğüm, 5.346 bağlantı, 155 topluluk**. Bu, gerçek API hesabı veya Windows cihaz kabulü değildir.
- Dış API hesapları, güncel ücretsiz kota, ses donanımı, mobil/Tailscale uçtan uca erişim ve profillerin gerçek kullanım kabulü ayrıca yapılmalıdır.
- 30 Kasım 2026 kaynak baskısı/kota kapısı/tekrarlı tanı doğrulaması: ilgili telemetri/agent/Hakem ve yerel API testleri **81 geçti**; tam paket **625 geçti, 41 atlandı**; `python -m compileall -q app tests` başarılı; son Graphify **2.995 düğüm, 5.407 bağlantı, 150 topluluk**. Host profilinde RAM %88–96 ve boş bellek 0,14–0,43 GB ölçüldü; Ember süreci başlatılmadı. Kota bilinmediği için gerçek provider handoff'u açılmadı; uygulama açılış/kullanım profili hâlâ açık.
- 30 Kasım 2026 Aşama 1 yaşam döngüsü ve HTTP reddetme gövdesi doğrulaması: ilgili sunucu testleri **34 geçti**; tam paket **634 geçti, 41 atlandı**; Python derleme ve arayüz/panel inline JavaScript kontrolleri başarılı; Graphify **3.014 düğüm, 5.435 bağlantı, 159 topluluk**. Son host boşta profili kullanılabilir RAM **0,13–0,15 GB** gösterdiğinden Ember açılış/kullanım profili güvenli koşul oluşana kadar yapılmadı.
- 1 Aralık 2026 yerel telemetri uç noktası doğrulaması: telemetri uç noktasının iki gizlilik/yerel erişim testi geçti; ilgili sunucu testleri **36 geçti**; tam paket **636 geçti, 41 atlandı**; Python derleme ve arayüz/panel inline JavaScript kontrolleri başarılı; Graphify **3.016 düğüm, 5.441 bağlantı, 155 topluluk**. Host boşta tanısı RAM **%88–96**, kullanılabilir RAM **0,13–0,45 GB** ve tek geçerli CPU örneği **%36** verdi. Ember çalışmadığından gerçek uygulama profili doğrulanmadı; kota bilinmiyor ve Hakem fail-closed durumda.
- 1 Aralık 2026 uygulama profiler'ı ve POST reddi keep-alive doğrulaması: telemetri/profil testleri **25 geçti**, sunucu dosyası **36 geçti**, tam paket **641 geçti, 41 atlandı**; `compileall` başarılı; Graphify **3.041 düğüm, 5.484 bağlantı, 169 topluluk**. `--ember` sabit loopback'tan en az iki benzersiz çalışan süreç örneğini toplar; uygulamayı başlatmaz ve yanıttan yalnız sınırlı metrikleri alır. En yeni üç host boşta örneği RAM **%93–94**, kullanılabilir RAM **0,22–0,23 GB**, iki CPU örneği **%22–23,5** verdi; sağlık portu bağlantıyı reddettiği için gerçek Ember profili güvenle alınmadı. Kota doğrulanmadı; Hakem paralel devri kapalı tutuyor.
