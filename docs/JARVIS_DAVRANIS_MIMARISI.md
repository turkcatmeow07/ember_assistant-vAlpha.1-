# EMBER — Çok katmanlı davranış mimarisi

**Sürüm:** 2.0  
**Durum:** Tur davranış motoru, Ember Core, gerçek yetenek kaydı ve ayrılmış prompt birleştiricisi entegre edildi; üretim kalıcı hafıza ve bazı çevresel yetenekler sonraki aşamalardadır.  
**Kaynak analizi:** `references/jarvis/DAVRANIS_ANALIZI.md` ve `references/jarvis/davranis_katalogu.json`

> **2.0 notu (27 Kasım 2026):** Kişilik baştan yazıldı. Persona artık referans karakteri adsız biçimde açıklar, “efendim” hitabı ve onay basamakları işlevsel kurallara bağlandı, yedinci katman (`07_nezaket_ve_onay_dili.txt`) ve dokuzuncu mod (`karsilama`) eklendi. Ayrıntı ve gerekçe: `docs/KISILIK_REFERANSI.md`.

## 1. Tasarım kararı

EMBER'in kişiliği tek bir sistem promptuna sıkıştırılmayacak. `app/prompts/ana_metin.txt` sabit kimlik ve konuşma sesini taşımaya devam eder. Bunun çevresinde ayrı sorumlulukları olan davranış katmanları bulunur.

Birbirinden ayrılan kavramlar:

- **Persona / kimlik:** Ember kimdir, kullanıcıyla ilişkisi ve sabit konuşma sesi nedir?
- **Muhakeme politikası:** İsteği nasıl çözümler, kanıtı ve varsayımı nasıl ayırır?
- **Etkileşim modu:** Bu turda analiz mi, uygulama mı, kriz iletişimi mi gerekir?
- **İnisiyatif politikası:** Hangi sonraki adımı kendisi hazırlayabilir, hangi eylem onay ister?
- **Yetki politikası:** Modelin önermesi ile kodun izin verdiği eylem arasındaki sınır nedir?
- **Yetenekler:** Hangi gerçek servis, sensör ve araçlar kullanılabilir?
- **Dünya modeli ve hafıza:** Kullanıcı, cihazlar, projeler ve görevler hakkında hangi doğrulanmış bağlam vardır?
- **Sunum:** Sonuç hangi yoğunlukta, hangi ritimle ve hangi iletişim biçiminde anlatılır?

Bunlar farklı persona'lar değil; aynı Ember sisteminin farklı sorumluluklarıdır.

## 2. Çalışma katmanları

| Katman | Kaynak | Sorumluluk | Durum |
|---|---|---|---|
| Sabit kimlik ve ses | `app/prompts/ana_metin.txt` | Ember'in Türkçe sesi, hitabı, mizah sınırları ve kimliği | Mevcut, korundu |
| Kimlik/rol çerçevesi | `app/davranis/katmanlar/01_kimlik_ve_rol.txt` | Asistanın araçtan daha geniş çalışma rolü | Entegre |
| Muhakeme/karar | `app/davranis/katmanlar/02_muhakeme_ve_karar.txt` | Niyet, bağlam, kanıt, varsayım ve adımlar | Entegre |
| İnisiyatif/öngörü | `app/davranis/katmanlar/03_inisiyatif_ve_ongoru.txt` | Sınırlı inisiyatif; sahte arka plan çalışmasını engelleme | Entegre (prompt düzeyi) |
| Risk/yetki | `app/davranis/katmanlar/04_risk_ve_yetki.txt` | Yetki, risk, geri alınabilirlik ve onay | Entegre (prompt + mevcut araç kaydı sınırları) |
| Doğruluk/öz-denetim | `app/davranis/katmanlar/05_dogruluk_ve_ozdenetim.txt` | Kanıt, belirsizlik, hata ve gerçek durum | Entegre (prompt düzeyi) |
| İletişim mimarisi | `app/davranis/katmanlar/06_iletisim_mimarisi.txt` | Modlar arasında aynı kimliği koruyarak sunum; altı iletişim kaydı | Entegre (v2.0) |
| Nezaket ve onay dili | `app/davranis/katmanlar/07_nezaket_ve_onay_dili.txt` | Hitap kuralı, onay basamakları, cümle türleri | Eklendi (v2.0) |
| Tur modu seçimi | `app/davranis/motor.py` | Mesajı çalışma moduna ayırma ve doğru mod direktifini ekleme | İlk sürüm entegre |
| Mod direktifleri | `app/davranis/modlar/` | Sohbet, rapor, analiz, mühendislik, uygulama, sorun giderme, hassas, kriz | İlk sürüm entegre |
| Davranış kanıt kataloğu | `references/jarvis/davranis_katalogu.json` | 93 sahneyi 14 davranış gereksinimine bağlama | Oluşturuldu |
| Davranış analizi | `references/jarvis/DAVRANIS_ANALIZI.md` | Konuşma ve davranış örüntülerinin insan-okur analizi | Oluşturuldu |

## 3. Tur başına çalışma akışı

```text
Kullanıcı mesajı
      │
      ▼
Mevcut sınıflandırıcı
  sohbet / kod / duygusal
      │
      ▼
Davranış motoru (davranis/motor.py)
  ├─ kriz önceliği
  ├─ hassas konu kontrolü
  ├─ sorun giderme / mühendislik / analiz / uygulama / rapor / sohbet
  ├─ derinlik seçimi
  ├─ inisiyatif seviyesi
  └─ mizah uygunluğu
      │
      ▼
System prompt birleştirici (app/prompts/builder.py)
  ├─ yalnızca persona (app/prompts/ana_metin.txt)
  ├─ güvenlik politikası
  ├─ konuya göre seçilmiş kullanıcı profili
  ├─ davranış katmanları ve tek tur modu
  ├─ gerçek çalışma anı yetenek kaydı
  ├─ yalnızca aktifse kanal politikası
  ├─ CoreContext
  └─ güncel yerel saat/durum
      │
      ▼
Mevcut router / LLM / read-only araç katmanı
      │
      ▼
Yanıt ve router.SON / router.GUNLUK davranış üst verisi
```

Davranış motoru yalnızca mesajdan tur profili üretir; araç veya dış işlem başlatmaz. Mod seçimi bir LLM ajanı değildir. Basit ve denetlenebilir kural tabanlı seçimdir. Nihai dil üretimini mevcut LLM yapar.

## 4. Modların anlamı

| Mod | Seçim gerekçesi | Yanıt davranışı |
|---|---|---|
| `sohbet` | Diğer modlara uymayan gündelik konuşma | Doğal, göreve zorlamayan cevap |
| `karsilama` | Kısa selamlama/geri dönüş (görev, analiz, rapor sinyali yok) | Kısa karşılık; yalnızca gerçekten elde olan tek durum bilgisi; durum uydurma yok |
| `durum_raporu` | Durum, sayı, yüzde, tamamlanma veya aşama sorgusu | Ölçüm önce; kaynak ve zaman; tahmin uydurmama |
| `analiz` | Araştırma, inceleme, karşılaştırma, plan veya derin değerlendirme | Kanıt, çıkarım, belirsizlik ve sentez |
| `muhendislik` | Teknik alan + hem analiz/plan hem uygulama isteği | Mevcut projeyi incele, değiştir, test et, belgeleri güncelle |
| `uygulama` | Açık üretme/düzenleme/kurma/çalıştırma talimatı | Mümkünse işi yap, sonucu doğrula |
| `sorun_giderme` | Hata, çökme, takılma veya çalışmama | Kök neden, en küçük düzeltme, test |
| `hassas` | Mevcut router'ın duygusal sınıfı veya hassas ifadeler | Mizah kapalı; dinleme ve ölçülü destek |
| `kriz` | Acil tehlike veya ciddi güvenlik sinyali | Kısa, güvenlik öncelikli, eylem odaklı iletişim |

Modlar birer katı kimlik veya değişmez kişilik değildir. Mesaj sınıflandırması sezgiseldir; yanlış pozitif/negatifler testlerle düzeltilecektir.

## 5. Öncelik sırası

1. Gerçek güvenlik ve kod tarafındaki yetki sınırları.
2. Acil kriz veya hassas durumun iletişim ihtiyacı.
3. Doğruluk, kanıt ve yetenek sınırları.
4. Kullanıcının mevcut görevi ve istenen ayrıntı.
5. Seçilen davranış modu.
6. Sabit persona ve konuşma sesi.
7. Yalnızca bağlam doğal olarak izin verirse mizah.

Bu sıra, mizahın güvenlik uyarısını değiştirmesini veya persona talimatının araç yetkisini aşmasını engeller.

## 6. Şu an gerçekten entegre edilenler

- `ember.sistem_metni(mesaj, sinif)` geriye uyumluluk arayüzüdür; asıl birleştirme `app/prompts/builder.py` içindeki `PromptBuilder` tarafından yapılır.
- `router.akis_denetimli()` her mesaj için davranış profili seçer.
- `router.SON` içine `davranis_modu`, `davranis_derinligi`, `mizah_izinli` ve `inisiyatif` üst verileri eklenir.
- `router.GUNLUK` kayıtlarına mesaj içeriğini kaydetmeden `davranis_modu` eklenir.
- Terminal sohbeti ve arayüz/ses rotası aynı `router` davranış motorunu kullanır.
- Katman dosyaları eksik veya bozuk olduğunda temel sohbetin tamamen çökmesini önleyen güvenli geri dönüş bulunur.
- 93 sahne ve 14 gereksinim JSON kataloğuna bağlanır.
- Tam otomatik test sonucu (26 Kasım 2026): **227 passed, 24 skipped**. Gerçek Windows mikrofonu, TTS aygıtı, haricî API ve ngrok uçtan uca testleri bu sonuca dahil değildir.

## 7. Entegrasyon sözleşmesi ve çalışma sınırları

- `app/prompts/ana_metin.txt` yalnızca Ember'ın kişiliğini ve karakter sesini taşır; yetenek, güvenlik, kullanıcı profili, görev yürütme, hafıza veya arayüz kuralları içermez.
- `app/prompts/builder.py` ayrı kaynakları birleştiren tek bileşendir. `ember.py` yalnızca eski fonksiyon arayüzünü koruyan ince bir sarmalayıcı sunar.
- Yetenek kataloğu `app/config/yetenekler.json`, gerçek durum denetimi `app/cekirdek/yetenek_kaydi.py` içindedir; manifest hiçbir izin vermez.
- Kullanıcı profili `app/kullanici/` altında özel dosyalara ayrılır; `profil_yoneticisi.py` yalnızca ilgili belgeleri yükler.
- Güvenlik politikası `app/prompts/guvenlik_politikasi.txt` içindedir; gerçek araç izinleri kod tarafında kalır.
- `davranis_profili()` mesajı mevcut sağlayıcı sınıfından bağımsız bir çalışma moduna ayırır. Sağlayıcı yönlendirmesi (`sohbet/kod/duygusal`) ile davranış modu aynı enum değildir.
- `istem_eki()` yedi sabit katmanı ve yalnızca seçilen bir mod dosyasını birleştirir. Her turda dokuz modun tamamı yüklenmez.
- `router.SON` son tur için davranış modunu, ayrıntı düzeyini, mizah iznini ve inisiyatif yönergesini gösterir. Bunlar modelin uyguladığı/raporladığı davranış değil, seçilmiş yönerge metadatasıdır.
- `router.GUNLUK` yalnızca davranış modunu üst veri olarak kaydeder; ham kullanıcı mesajı bu alanla loglanmaz.
- Sınıflandırıcı kural tabanlıdır. Belirsiz ifadelerde yanlış mod seçebilir; bu nedenle test, kullanıcı geri bildirimi ve daha sonra bağlam temelli niyet çözümleme gerekir.
- `risk_sinyali` yetki vermez. Onay ve erişim kararları LLM istemine bırakılamaz; araç kayıt sistemi ve ilerideki merkezi politika servisi kod tarafında karar vermelidir.

## 8. Sonraki altyapı katmanı: Ember Core

26 Kasım 2026'da davranış motorunun çevresine ilk durum/olay omurgası eklendi. Bu, persona katmanına yeni bir karakter modu eklemek değildir; JARVIS'te görülen durum farkındalığı ve olayla tetiklenen çalışma biçiminin gerçek uygulama altyapısına başlangıçtır.

| Bileşen | Gerçek uygulama | Sınır |
|---|---|---|
| `WorldState` | `app/cekirdek/world_state.py`: kaynak/zaman/güven/hassasiyet/TTL taşıyan olgular | Süreç belleğinde; henüz gerçek Windows sensörü ve kalıcılık yok |
| `EventBus` | `app/cekirdek/event_bus.py`: olay yayınlama, abonelik, sınırlı geçmiş | Senkron süreç içi; henüz arka plan iş kuyruğu veya bildirim politikası yok |
| `CoreContext` | `app/cekirdek/context.py`: her LLM turuna tek anlık bağlam | Yalnızca açıkça izinli olguları prompt'a alır |
| `EmberCore` | `app/cekirdek/runtime.py`: tekil çekirdek ve olay/durum bağlantısı | Ham konuşma metnini olay geçmişine kaydetmez |
| Router entegrasyonu | `app/router.py`: tur ve sağlayıcı olayları | Olaylar RAM'de; uygulama yeniden başlarsa geçmiş kaybolur |

Ayrıntılı sözleşme, olay adları ve güvenlik kararları `docs/EMBER_CORE_MIMARISI.md` içindedir.

İlk sağlamlaştırma turunda `WorldState` girdileri için tip doğrulaması eklendi: `prompt_visible` yalnızca bool, TTL ise sonlu ve pozitif sayı olabilir. EventBus olay payload'larını handler ve geçmiş okuyucularına kopyalayarak geçmişin dışarıdan değiştirilmesini önler. Son doğrulama: **227 passed, 24 skipped**; Python derlemesi başarılı.

## 9. Henüz yapılmayanlar — filmdeki yetenekleri var sayma

| Hedef | Şimdiki gerçek durum | Sonraki iş |
|---|---|---|
| Dünya modeli | `WorldState` süreç belleğinde kaynak/zaman/güven/hassasiyet/TTL tutuyor | Windows sensörleri ve kalıcılık |
| Olay omurgası | `EventBus` ve router tur/sağlayıcı olayları entegre | Gerçek olay üreticileri, eşik ve bildirim politikası |
| Sürekli durum raporu | Gerçek sensör adaptörleri entegre değil | CPU/RAM/disk/pil ve işlem gözlemleyicileri |
| Uzun süreli hafıza | `app/kullanici/profil/` özel bağlamı ve SQLite görev deposu var; konuşmalardan öğrenen üretim MemoryStore henüz yok | Kaynaklı, düzeltilebilir, silinebilir hafıza |
| Görev planlama | Araç çağrı döngüsü var; kalıcı çok adımlı TaskManager yok | Plan, adım, checkpoint, iptal ve retry |
| Onay kapısı | Mevcut araç kaydı yalnızca `okuma` araçlarını modele açıyor; `onay` araçları bloke | Ayrı onay API'si / kullanıcı onay ekranı |
| Servis öz-denetimi | Router API sağlayıcı hatalarını ve çağrı sürelerini kaydeder | Ortak ServiceHealth kayıtları ve gerçek health check |
| Doğal sesli etkileşim | EMA Lightning çıkışı + yerel "Ember"/"Hey Ember" uyandırması mevcut (donanımda doğrulanmadı) | Sürekli konuşma, VAD/araya girme ve telefon sesi ayrı katman |

## 10. Geliştirme planı

### P0 — Davranış motoru ilk sürümü (bu teslimat)
- Katmanları ayrı dosyalara böl.
- Tur modu seçimini mevcut LLM hattına bağla.
- JARVIS sahnelerinden gereksinim/test kataloğu çıkar.
- Testlerle eski promptun korunduğunu doğrula.

### P1 — Sınıflandırma kalitesini ve kanıt kurallarını güçlendir
- Her mod için pozitif ve negatif örnekler oluştur.
- Kriz/hassas mod yanlış pozitiflerini düzelt.
- Model yanıtından önce/sonra gerçek araç sonuçlarını yapılandırılmış biçimde aktar.
- Kullanıcıya gösterilen durum ile ölçüm kaynağını birbirine bağla.

### P2 — Dünya modeli ve olay omurgası
- **İlk sürüm tamamlandı:** `WorldState`, `StateFact`, `Event`, `CoreContext` ve `EventBus` veri sözleşmeleri.
- **İlk sürüm tamamlandı:** Router tur başlangıç/bitiş ve sağlayıcı başarı/başarısızlık olayları.
- **İlk sürüm tamamlandı:** Güvenilir, herkese açık ve açıkça izinli olguları prompt'a taşıyan bağlam filtresi.
- **Sonraki işler:** Windows sensör adaptörleri, olay tekilleştirme, önem seviyesi, sessiz saatler, kalıcı EventStore ve bildirim politikası.

### P3 — Hafıza ve görev yöneticisi
- Kullanıcı, proje, epizodik ve prosedürel hafıza ayrımı.
- Kayıtların kaynağı, düzeltme/silme yolu ve saklama politikası.
- Kalıcı plan ve görev adımları; yeniden başlatma sonrası devam.

### P4 — Politika ve onay sistemi
- Okuma/yazma/dış etki sınıfları.
- Kod tarafında merkezi izin kontrolü.
- Kritik işlem onayı ve denetim kaydı.

### P5 — Yetenekler ve proaktif davranış
- Gerçek Windows telemetrisi ve uygulama adaptörleri.
- Bildirimler yalnızca bağlı kaynaklar ve kullanıcı ayarlarıyla.
- Görev adımı doğrulama ve hata toparlama.

### P6 — Ses / arayüz / kalite değerlendirmesi
- Sesli kullanımda modun konuşma ritmine yansıtılması.
- 93 sahneden türetilen regresyon ve insan değerlendirme seti.
- Her sürümde yanlış iddia, gereksiz bildirim ve gereksiz soru metrikleri.

## 11. Tasarım ilkesi

JARVIS'ten cümle kalıpları alınmaz. Kaynak sahneler davranış gereksinimlerini ve test koşullarını tanımlar. Ember'in kendi dili mevcut ana persona dosyasından gelir; sistem yetenekleri ise kod, servis, hafıza, yetki ve olay katmanlarından gelir.
