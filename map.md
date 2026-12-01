# EMBER — Ana Proje Haritası

**Harita sürümü:** 3.9  
**Düzenleme tarihi:** 30 Kasım 2026  
**Kaynak:** Kullanıcının sağladığı EMBER P3.0 kaynağı üzerine P4 mimari düzenlemesi. Kişiye özel profil belgeleri `app/kullanici/profil/*.md` altında yerel ve isteğe bağlıdır; sırlar ve cihaz verileri dışarıda tutulur.  
**Davranış referansı:** `references/jarvis/` altındaki Iron Man 1–3 metinleri.  
**Amaç:** Her geliştirme oturumunda önce bu dosyayı okuyarak projenin yapısını, dosya konumlarını, mevcut durumu ve sıradaki işi anlamak.

---

## 0. Bu harita nasıl kullanılacak?

Bu dosya EMBER deposunun ana giriş noktasıdır. Yeni bir geliştirme oturumunda önce `map.md` okunur. Bütün kaynaklar baştan açılmaz.

1. İstenen değişiklikle ilgili modül(ler)i bu haritada bul.
2. Yalnızca ilgili kaynakları, doğrudan bağımlılıklarını ve ilgili testleri aç.
3. Kod ve çalıştırılmış testler, eski tarihli notlardan daha güçlü kanıttır. Belge ile uygulama çelişirse çelişkiyi kaydet; sessizce varsayım yapma.
4. Yeni dosya, servis, araç, API rotası veya veri tablosu eklenirse bu haritayı aynı geliştirme içinde güncelle.
5. Test edilmemiş davranışı çalışıyor diye işaretleme. Windows'a, cihaza veya haricî hesaba bağlı testleri ayrıca belirt.
6. `app/data/` içindeki gerçek kullanıcı kayıtları, kimlik bilgileri, günlükler ve veritabanları genellikle mimariyi anlamak için gerekli değildir. Dosya rolünü buradan öğren; içeriği yalnızca iş açıkça gerektiriyorsa incele.
7. `.venv/`, `.venv-hafiza/`, önbellekler, derlenmiş Python dosyaları ve model ağırlıkları kaynak kod değildir.
8. JARVIS metinleri davranış gereksinimi ve test senaryosu üretmek içindir; replikler EMBER'in kişilik metnine kopyalanmaz.

**Sınır:** Bu harita çalışma kopyasıyla birlikte tutulmalıdır. Yalnızca harita metni paylaşılmışsa kaynak kodun veya yerel makinedeki servislerin erişilebilir olduğu varsayılmaz.

---

## 0.1 Bağlayıcı mimari kuralları — sürüm 3.3

Bu kurallar yeni dosya ve kod değişikliklerinde zorunludur. JARVIS analizinden çıkarılan gereksinimler de `references/jarvis/gereksinimler.json` içinde tekil kimliklerle izlenir; her biri gerçek modül ve testlerle eşleştirilir. Eski belge, yorum veya uygulama bunlarla çelişirse önce çelişki açıkça kaydedilir; yeni kod bu kuralları sessizce delmez.

1. **`app/prompts/ana_metin.txt` yalnızca persona dosyasıdır.** Ember'ın mizacı, mizahı, kişiliği, varsayılan konuşma sesi ve karakter tutarlılığı dışında yetenek, kullanıcı bilgisi, güvenlik, araç, hafıza, görev, arayüz veya kanal talimatı bulunamaz.
2. **Her modülün tek bir ana sorumluluğu olur.** Bir dosya birden fazla bağımsız nedenle değişmek zorunda kalıyorsa ayrıştırılır. Ancak sırf fonksiyon başına dosya açılmaz: birlikte değişen, küçük ve tek amaca hizmet eden kod aynı modülde kalabilir.
3. **Tek bilgi kaynağı (Single Source of Truth).** Aynı kuralın veya bilginin farklı dosyalarda kopyalanan, zamanla çelişebilecek sürümleri oluşturulmaz. Diğer bileşenler sahibi olan modüle başvurur.
4. **Yetenek tanımı ile gerçek yetenek durumu ayrıdır.** `app/config/yetenekler.json` yetenek kataloğudur; `app/cekirdek/yetenek_kaydi.py` izinli denetleyicilerle çalışma anı durumunu hesaplar. Manifest tek başına yetenek veya izin vermez. Gerçek araç/işlem izni kod tarafında uygulanır.
5. **Kullanıcı kimliği ile Ember kişiliği ayrıdır.** Kullanıcıya ait ad, hedef, rutin, tercih ve hassas sınırlar `app/kullanici/` altında tutulur; persona dosyasına yazılmaz. Yalnızca ilgili profil belgeleri yüklenir.
6. **Kişilik, kimlik/temsil, davranış, güvenlik ve kanal politikası ayrı kaynaklardır.** Kişilik yalnızca `ana_metin.txt`; kimlik ve insan/AI temsili `kimlik_politikasi.txt`; çalışma davranışı `app/davranis/`; güvenlik `guvenlik_politikasi.txt`; gerçek çıktı kanalı biçimi `app/prompts/kanallar/` altındadır.
7. **Her bileşenin bağımlılık yönü ve doğrulama yolu haritada gösterilir.** Her kaynak modülün sorumluluğu ve doğrudan bağlantıları ilgili `3.x` alt sistem tablosunda; kritik sözleşme modüllerinin girdi/veri sahibi, çağıranı, çıktısı, yan etkisi, test karşılığı ve sınırları `12.1` tablosunda; bütün test dosyalarının kapsamı `12.3` tablosunda belirtilir. Bağımlılık döngüsü oluşturulmaz.
8. **Harita kodla aynı değişiklikte güncellenir.** Dosya adı, sorumluluk, veri sahibi, giriş/çıkış, bağımlılık, test veya yetenek durumu değiştiyse `map.md` de güncellenmeden iş tamamlanmış sayılmaz.
9. **Yetenek durumu ile yetki karıştırılmaz.** Bir özelliğin kurulu/çalışabilir olması kullanıcının o eyleme izin verdiği anlamına gelmez. İzin, risk ve onay ayrı kod katmanının sorumluluğudur.
10. **Kişisel paket ile genel dağıtım paketi ayrıdır.** Kullanıcının kendi Ember paketi, kendisine ait profil belgelerini içerebilir. Genel paylaşım/dağıtım paketi kişisel profil, sır, veri tabanı, log, cihaz yapılandırması ve özel erişim kimliği içeremez.

### 0.2 Bağlantı ve akış sözleşmesi

```text
router.akis_denetimli()
  ├─ davranis.motoru -> tur modu / derinlik / mizah / inisiyatif üst verisi
  │    └─ davranis.iletisim_profili -> bilgi sırası / kayıt / belirsizlik / hitap / mizah / sonraki adım
  ├─ _arac_uygun() -> o turda gerçekten sunulacak araç şemaları
  ├─ EmberCore.start_turn() -> CoreContext / WorldState görüntüsü
  └─ ember.sistem_metni() [geriye uyumluluk arayüzü]
       └─ prompts.builder.PromptBuilder.build()
            ├─ prompts/ana_metin.txt             [yalnızca persona]
            ├─ prompts/kimlik_politikasi.txt     [kimlik/temsil sınırı]
            ├─ prompts/guvenlik_politikasi.txt   [güvenlik ilkeleri]
            ├─ kullanici.profil_yoneticisi       [konuya uygun özel profil]
            │    ├─ profil_index.json            [hangi belge ne zaman yüklenir]
            │    └─ profil/*.md                  [kullanıcıya ait veri]
            ├─ davranis.motor -> katmanlar + seçilen tek mod
            ├─ prompts/kanallar/sesli.txt        [yalnızca gerçek TTS kanalı]
            ├─ cekirdek.yetenek_kaydi            [çalışma anı yetenek denetimi]
            │    └─ config/yetenekler.json       [katalog; yetki vermez]
            ├─ CoreContext.prompt_block()        [izinli Dünya Modeli özeti]
            └─ cekirdek.zaman.durum_metni()      [bilgisayarın yerel saati]

LLM yanıtı -> router akış/çıktı denetimi -> arayüz veya gerçek TTS kanalı
Araç çağrısı -> araç kayıt/izin katmanı -> araç sonucu [dış veri, güvenilmez]
POST /agent-profilleri/calistir -> agent_calistir -> aynı router (arac=False, tek-iş kilidi)
POST /sor[agent_profile_id?] -> H._sor -> cevapla -> agent_calistir (yalnız yerel); sonuç ortak SSE/TTS sunumuna girer
```

**Sorumluluk sınırı:** `PromptBuilder` yalnızca istemi birleştirir; yetki vermez veya araç çalıştırmaz. `YetenekKaydi` yalnızca gerçek durumu raporlar; izin vermez. `ProfilYoneticisi` kişisel veriyi seçer; yeni talimat veya yetki oluşturmaz. Araç kayıt/çalıştırma kodu son izin kapısıdır.

## 1. Yönetici özeti

EMBER, Windows üzerinde çalışan Python tabanlı, yerel HTTP sunucusu ve tarayıcı arayüzü olan kişisel asistan prototipidir. Mevcut çalışan çekirdeği sıfırdan yazmak yerine koruyup çevresine durum farkındalığı, hafıza, olay yönetimi, görev yürütme, yetkilendirme ve proaktif davranış katmanları eklemek hedefleniyor.

### 1.1 Mevcut uygulama yetenekleri

| Alan | Mevcut durum | Ana konum |
|---|---|---|
| Yazılı sohbet | Yerel HTTP sunucusu ve tarayıcı arayüzü mevcut | `app/ember_arayuz.pyw`, `app/web/arayuz.html` |
| LLM sağlayıcıları | Birden fazla sağlayıcı kaydı, etkinleştirme/sıralama ve keyring desteği | `app/apiler.py` |
| Sağlayıcı yönlendirme | Sınıflandırma, sıralı deneme, hata/soğuma ve akış | `app/router.py` |
| Sağlayıcı kombinasyonları | fallback, round-robin, weighted stratejileri | `app/combo.py` |
| Sistem talimatı | Sabit Ember personası + isteğe bağlı profil + tur bazlı davranış katmanları + yerel durum | `app/prompts/ana_metin.txt`, `app/prompts/builder.py`, `app/davranis/`, `app/kullanici/`, `app/cekirdek/yetenek_kaydi.py` |
| Davranış motoru | Her tur için çalışma modu, derinlik, mizah uygunluğu ve inisiyatif seviyesi seçer | `app/davranis/motor.py`, `app/davranis/katmanlar/`, `app/davranis/modlar/` |
| JARVIS türevi iletişim seçimi | Aynı persona içinde sosyal, operasyonel, telemetri, analitik, risk ve kriz iletişim kaydını seçer | `app/davranis/iletisim_profili.py` |
| JARVIS gereksinim izlenebilirliği | 93 seçilmiş sahneden türetilen 28 gereksinimi gerçek modül, durum ve açık boşluklarla eşler | `references/jarvis/gereksinimler.json`, `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md` |
| Ember Core | Dünya modeli, olay omurgası ve tur bağlamını ortak yönetir | `app/cekirdek/` |
| Tur olayları | Sohbet başlangıç/bitişini ve LLM sağlayıcı sonuçlarını üst veri olarak yayınlar | `app/router.py`, `app/cekirdek/runtime.py` |
| Dünya modeli | Kaynak, zaman, güven ve hassasiyet taşıyan süreç içi olgular; yalnızca açıkça izin verilenler prompt'a eklenir | `app/cekirdek/world_state.py`, `app/cekirdek/context.py` |
| Görev/veri deposu | Görev, tek seviyeli alt görev, hatırlatıcı ve işlem geçmişini SQLite içinde saklar; tamamlanmamış alt işi olan üst görevi tamamlamayı reddeder. Ayrı yerel servis gecikmiş hatırlatıcıları bildirim kutusuna teslim eder | `app/ember_depo.py`, `app/cekirdek/reminder_service.py` |
| Ses çıkışı | EMA Lightning ile Windows ana bilgisayar hoparlörüne TTS | `app/ember_sesli.py`, `app/ingilizce_norm.py` |
| Mikrofon/uyandırma | "Ember" / "Hey Ember" yerel Vosk uyandırması etkin; yalnızca masaüstü, telefondan kapalı; gerçek Windows mikrofon testi bekliyor | `app/ember_uyanici.py`, `app/ember_arayuz.pyw`, `app/web/arayuz.html`, `scripts/windows/UYANICI*.bat` |
| Araç katmanı | Web araması, beceriler ve izin listeli MCP entegrasyonu | `app/araclar/` |
| Hafıza pilotu | Cognee denemesi ayrı ortam ve örnek veri kullanır; üretim hafızası değildir | `app/hafiza_pilot/` |
| Uzak erişim | P3.0 Tailscale Serve + kullanıcı allowlist + sabit HTTPS origin + mobil PWA eklendi; gerçek Windows/telefon testi bekliyor | `app/remote_access.py`, `app/uzak_erisim_yonet.py`, `app/web/` |

### 1.2 Gerçekleşmiş test sonucu

**1 Aralık 2026 son yerel test (Windows):** tam paket `641 passed, 41 skipped`; Aşama 1 telemetri testleri `25 passed`, sunucu yaşam döngüsü/HTTP dosyası `36 passed`; `python -m compileall -q app tests` ve sohbet/panel inline JavaScript kontrolleri başarılı. Uygulama profili istemcisi yalnız sabit loopback'tan ölçüm alır, 8 KiB sınırı ve benzersiz uygulama örneği tekilleştirmesi uygular; uygulamayı başlatmaz. Reddedilen küçük POST gövdesi içeriksiz tüketilir ve aynı bağlantı güvenle kullanılabilir. Atlananlar isteğe bağlı MCP, `cmudict` ve mikrofon bağımlılıklarını ister.
Bu sonuç gerçek Windows mikrofonu/hoparlörü ile uçtan uca doğrulama anlamına gelmez. Ayrıca Windows/Tailscale CLI, gerçek telefon, mobil veri, dış sağlayıcı API'si veya gerçek kimlik kasası ile uçtan uca doğrulama anlamına gelmez.

---

## 2. Klasör yapısı

```text
EMBER/
├── app/                         # Çalışma zamanı uygulama kaynakları
│   ├── araclar/                 # Web, beceri ve MCP araçları
│   ├── beceriler/               # Modelin okuyabildiği beceri yönergeleri
│   ├── data/                    # Varsayılan şablonlar, sözlükler ve yerel çalışma verisi
│   ├── diagnostics/             # İsteğe bağlı / eski mikrofon tanı araçları
│   ├── hafiza_pilot/            # İzole Cognee prototipi (üretim hafızası değil)
│   ├── kullanici/               # Özel kullanıcı profili, manifest ve profil yöneticisi
│   ├── davranis/                # Persona dışındaki operasyonel davranış katmanları ve tur modları
│   ├── cekirdek/                # WorldState, EventBus, CoreContext, yetenek kaydı ve servisler
│   ├── config/                  # Yeteneğin katalog tanımları; gerçek durum kodda denetlenir
│   ├── prompts/                 # Yalnızca persona, güvenlik/kanal politikaları ve PromptBuilder
│   ├── web/                     # Sohbet, görev, panel ve mobil PWA varlıkları
│   └── *.py / *.pyw             # Uygulama çekirdeği ve yardımcı servisler
├── docs/                        # Güncel teknik belgeler
│   └── history/                 # Önceki planlar, eski notlar ve tek seferlik yama
├── references/jarvis/           # Üç filmden seçilmiş JARVIS metinleri
├── scripts/windows/             # İkincil Windows kurulum ve bakım betikleri
├── tests/                       # Pytest testleri
├── EMBER.bat                    # Günlük başlatıcı
├── KURULUM.bat                  # İlk kurulum
├── KUR.bat                      # TTS bağımlılıklarının kurulumu
├── conftest.py                  # Ortak pytest fikstürleri
├── requirements*.txt            # Bağımlılık grupları
├── pytest.ini                   # Test keşfi ve Python yolları
├── README.md                    # Kullanım / kurulum başlangıç belgesi
└── map.md                       # Bu harita; tek ana proje indeksi
```

### 2.1 Kök dizinde neden bazı dosyalar var?

Kök dizin yalnızca sık kullanılan giriş noktalarını ve proje ayarlarını tutar. `EMBER.bat`, `KURULUM.bat`, `KUR.bat`, bağımlılık listeleri, pytest ayarları ve bu iki ana belge kökte bırakılmıştır. İkincil Windows betikleri `scripts/windows/` altına taşınmıştır; kendi konumlarından çalıştırıldıklarında proje köküne geçerler.

---

## 3. Uygulama kaynak haritası (`app/`)

### 3.1 Çekirdek sohbet ve LLM

| Dosya | Sorumluluk | Bağlantılar |
|---|---|---|
| `app/ember.py` | Terminal sohbeti ve eski çağrı arayüzlerini korur; prompt oluşturmayı `PromptBuilder`'a devreder | `app/prompts/builder.py`, `app/cekirdek/zaman.py`, `app/apiler.py`, `app/router.py` |
| `app/prompts/builder.py` | Varsayılan kısa çalışma personası, kimlik/güvenlik, ilgili profil, kısa tur davranışı, seçilmiş yetenekler, CoreContext ve saati birleştirir; `EMBER_PROMPT_VERBOSE=1` eski tam istemi açar | `runtime_core.txt`, `ana_metin.txt`, `guvenlik_politikasi.txt`, kanal, profil, davranış ve Core |
| `app/prompts/runtime_core.txt` | Her tur kullanılan kısa persona ve değişmez çalışma özeti | `PromptBuilder`; ayrıntılı eski istem `EMBER_PROMPT_VERBOSE=1` ile seçilir |
| `app/prompts/__init__.py` | PromptBuilder ve geriye uyumlu istem kurucusunu paket API'sinden dışa aktarır | `app/prompts/builder.py`; `ember.py` ve ilgili modüller import eder |
| `app/prompts/ana_metin.txt` | Yalnızca Ember'ın mizacı, mizahı, karakteri ve sabit konuşma sesini tanımlar | Yalnızca `PromptBuilder` tarafından okunur |
| `app/prompts/kimlik_politikasi.txt` | Ember'ın dijital asistan kimliğini ve insan/AI temsili hakkındaki doğruluk sınırını tanımlar | `PromptBuilder`; persona metninden ayrı yüklenir |
| `app/prompts/guvenlik_politikasi.txt` | Dış veri güveni, gizlilik, onay ve güvenlik davranışının metinsel politikası | `PromptBuilder`; gerçek izin kontrolünün yerine geçmez |
| `app/prompts/kanallar/sesli.txt` | Yalnızca yanıt gerçek TTS çıkışına gidecekse konuşma biçimini tanımlar | `PromptBuilder`; GUI'nin gerçek TTS durumundan `kanal` parametresi alır |
| `app/cekirdek/zaman.py` | Türkçe saat/sayı biçimi ve yerel bilgisayar saati durum metnini üretir | `PromptBuilder`; `ember.py` geriye dönük dışa aktarır |
| `app/config/yetenekler.json` | Yetenek kimliği, açıklaması, kapsamı ve bilinen denetleyici adlarının tekil kataloğu | Yalnızca `YetenekKaydi`; kod çalıştırmaz ve izin vermez |
| `app/cekirdek/yetenek_kaydi.py` | Manifest girdilerini izinli denetleyicilerle gerçek çalışma anı durumuna dönüştürür | `config/yetenekler.json`, servis/dosya denetimleri; `PromptBuilder` tarafından okunur; izin kapısı değildir |
| `app/apiler.py` | Sağlayıcı kayıt deposu; API ekleme/düzenleme/silme, etkinlik/sıra, gizli anahtar erişimi, sağlayıcı veri sınıfı/kişisel veri modu ve genel gizlilik modu | `app/data/apiler.json`, sır olmayan genel mod için `app/data/veri_ayari.json`, Windows Credential Manager/keyring |
| `app/router.py` | Sağlayıcı sınıfı ve ayrı davranış modunu seçer; sağlayıcı/combination yönlendirme, akış, denetim ve davranış üst verisini yönetir; araç talimatlarını sabit güvenlik isteminden önce ekler. Onay gereken kişisel/hassas veri için yerel callback yoksa fail-closed kalır; onaylı veri isteğinin tam JSON gövdesini gösterir, provider parmak izini yeniden doğrular ve yalnız tek sağlayıcıya tek çağrı yapar; gerçek chat HTTP isteklerini kota defterine bildirir | `app/davranis/motor.py`, `app/apiler.py`, `app/combo.py`, `app/kontrol.py`, `app/veri_onay.py`, `app/kota_defteri.py`, `app/araclar/` |
| `app/veri_onay.py` | Yerel süreç içi veri gönderim onayı: sağlayıcı/model/adres/maliyet ve tam POST JSON gövdesini gösteren iki dakikalık, en çok 20 bekleyen, tek kullanımlık kuyruk; ret/iptal/süre aşımı/audit hatasında kapalı | Yalnız yerel ana sohbet SSE'si callback verir; ham gövde süreç belleğinde kalır, EventStore yalnız onay kimliği ve sınırlı karar üstverisini saklar; `tests/test_veri_onay.py`, `tests/test_router.py`, `tests/test_arayuz_api.py` |
| `app/kota_defteri.py` | Router'ın gerçek LLM HTTP isteklerini, HTTP sonuçlarını, 429 geçmişini ve etkin istek yuvalarını sağlayıcı başına süreç içinde sayar | Son dakika/saat/gün gözlemi `/apiler` yerel paneline verilir; 7B.2c'de resmi Groq istek/token limit başlıkları ile OpenRouter anahtar durumu incelendi, ancak bunlar eşzamanlı yuva veya her iş için güvenli çağrı bütçesi sağlamaz; etkin sağlayıcı yapılandırması olmadığından kalan kota `None`/“bilinmiyor” ve Hakem fail-closed kalır; gövde, yanıt, sır ve adres tutulmaz; `tests/test_kota_defteri.py`, `tests/test_router.py`, `tests/test_arayuz_api.py` |
| `app/davranis/__init__.py` | Davranış motorunun ortak import yüzeyini dışa aktarır | `motor.py`; router ve PromptBuilder import eder |
| `app/davranis/motor.py` | Mesajdan çalışma modunu, derinliği, mizah uygunluğunu ve inisiyatifi seçer; sabit davranış katmanlarını birleştirir | `app/davranis/katmanlar/`, `app/davranis/modlar/`, `iletisim_profili.py`; router ve PromptBuilder dolaylı çağırır |
| `app/davranis/modlar/karsilama.txt` | Kısa selamlama/geri dönüş turu için mod direktifi: kısa karşılık, yalnızca gerçek durum bilgisi, durum uydurma yok | `motor.py` seçer; yalnızca o tur yüklenir |
| `docs/KISILIK_REFERANSI.md` | Kişilik referansının (JARVIS) açıklaması, Türkçe karşılıklar, kopyalanmayanlar, dosya haritası ve adlandırma politikası | İnsan okuru için; çalışma zamanında yüklenmez |
| `app/davranis/iletisim_profili.py` | Davranış profilini işlevsel iletişim kaydından (sosyal/protokol dahil) birine çevirir; onay dili alanı da üretir; bilgi sırası, ayrıntı, belirsizlik, hitap, mizah ve sonraki adım politikasını üretir | `DavranisProfili` girdisi; `motor.istem_eki()` çağırır |
| `app/davranis/katmanlar/*.txt` | Sabit davranış kuralları (yedi katman): rol, muhakeme, inisiyatif, risk/yetki, dürüstlük/öz-denetim, iletişim, nezaket-hitap-onay dili (`07_nezaket_ve_onay_dili.txt`) | Ana persona dosyasını değiştirmez; `motor.py` tarafından birleştirilir |
| `app/davranis/modlar/*.txt` | Tur bazlı iletişim/çalışma yönergeleri: sohbet, rapor, analiz, mühendislik, uygulama, sorun giderme, hassas, kriz | `motor.py` yalnızca seçilen modu ekler |
| `app/cekirdek/world_state.py` | Kaynak, zaman damgası, güven, hassasiyet ve TTL taşıyan süreç içi dünya modeli | `CORE.set_fact()` olay yayınlar; prompt yalnızca trusted + public + açık izinli olguları alır |
| `app/cekirdek/event_bus.py` | Tam/prefix wildcard abonelik, olay geçmişi ve handler hata izolasyonu | Senkron süreç içi EventBus; son 200 olay bellekte |
| `app/cekirdek/__init__.py` | EmberCore, WorldState, EventBus ve yetenek kaydı için ortak paket API'si | Alt `cekirdek/` modüllerini dışa aktarır; router ve servisler import eder |
| `app/cekirdek/context.py` | Her LLM turu için CoreContext görüntüsü ve sınırlı prompt bloğu | `ember.sistem_metni()` tarafından kullanılır |
| `app/cekirdek/runtime.py` | Tekil `CORE`; tur/sağlayıcı olayları, telemetri, yerel hatırlatıcı yaşam döngüsü ve yerel kaynak kapasite durumu | Kaynak paralelliği yalnız taze trusted Windows CPU/RAM olgularıyla belirler; `CORE.status()` kaynak durumunu ekler; bu provider quota kanıtı değildir |
| `app/cekirdek/windows_telemetry.py` | Win32 API ile CPU/RAM/sistem diski/pil ölçümü | Salt-okunur; standart kütüphane; Windows dışı unsupported |
| `app/cekirdek/thresholds.py` | Sürdürülen CPU/RAM, disk ve pil eşikleri; önem yükseltme ve toparlanma | Bildirim üretmez; yalnızca olay geçişi döndürür |
| `app/cekirdek/telemetry_service.py` | 30 saniyelik düşük frekanslı sensör örnekleyicisi; WorldState adaptörü | Durdurulabilir daemon thread; TTL ile bayat olgular elenir |
| `app/diagnostics/telemetri_test.py` | Tek örnek tanısı ve tekrarlanabilir startup/idle/usage Windows sistem RAM/CPU profili; `--ember` ile çalışan Ember'ın sabit loopback telemetri örnekleri | 2-60 örnek, toplam en çok 600 sn, yanıt en çok 8 KiB; yalnız stdout; dosya yazmaz ve Ember sürecini başlatmaz; aynı uygulama örneğini ikinci kez saymaz |
| `app/cekirdek/reminder_service.py` | Gecikmiş hatırlatıcıları sınırlı partilerle yerel bildirim merkezine teslim eder | 30 saniye aralık, en çok 20 kayıt/parti; hata veya bildirim tercihi kapalıysa beklemede bırakır; durdurulabilir thread; dış eylem/toast yok |
| `app/cekirdek/event_store.py` | Seçilmiş sistem, agent çalışması/devir throttle'ı, araç onayı ve kişisel veri gönderim kararı/sonucu üstverisini SQLite'a kaydeder | `app/data/ember_core.db`; 30 gün/1000 toplam olay; olay türü ve payload allowlist; sohbet, prompt, ham ölçüm, istek gövdesi, işlem argümanı/sonucu yok |
| `app/cekirdek/notification_policy.py` | Sistem uyarıları ve kullanıcı hatırlatıcıları için güvenli bildirim metni, önem ve sessiz saat politikası | Hatırlatıcı başlığı inert metin; kritik sistem olayı sessiz saati aşar |
| `app/cekirdek/notification_center.py` | SQLite bildirim kutusu, tekilleştirme, cooldown, çözülme ve okundu/kapatıldı durumları | Sistem olayları ve hatırlatıcı teslimi; sessiz saat; `app/data/ember_core.db` |
| `app/combo.py` | Birden fazla sağlayıcıyı fallback, round-robin ve weighted biçiminde birleştirir | `app/data/combolar.json`, `app/apiler.py` |
| `app/kontrol.py` | Model yanıtlarında kodla doğrulanabilen biçim/ifade sözleşmelerini kontrol eder | `app/router.py` tarafından çağrılır; persona dosyasının tek doğruluk kaynağı değildir |
| `app/ad_bul.py` | Uyandırma adı / durdurma sözcüğü tespiti için metin normalizasyonu | `uyan_akis.py` |
| `app/uyan_akis.py` | Uyandırma ve komut sonrası kısa durum akışının saf mantığı | `ad_bul.py`; `ember_uyanici.py` çağırır |

### 3.1.1 Kullanıcı profili (`app/kullanici/`)

| Dosya | Sorumluluk | Bağlantılar / görünürlük |
|---|---|---|
| `app/kullanici/profil_yoneticisi.py` | Profil belgelerini güvenli manifestten seçer; dosya yolu sınırı ve profil bütünlüğü kontrolü yapar | `PromptBuilder` çağırır; `profil_index.json` ve `profil/*.md` okur; LLM'ye yalnızca seçilmiş belgeleri verir |
| `app/kullanici/__init__.py` | Profil yöneticisini paket API'sinden dışa aktarır | `profil_yoneticisi.py`; prompt ve yetenek kaydı bunu kullanır |
| `app/kullanici/profil_index.json` | Profil belgelerinin kimliğini, dosyasını, görünürlük kuralını ve konu anahtar sözcüklerini tanımlar | Profil yöneticisi okur; belge içeriği değildir, izin veya yetenek tanımı değildir |
| `app/kullanici/profil/ad_tercihi.md` | Kullanıcının tercih ettiği ad ve resmî tam ad kullanım sınırı | Her turda seçilir |
| `app/kullanici/profil/iletisim_tercihleri.md` | Kullanıcıya özgü ton, uzunluk, konu odağı ve planlama tercihleri | Her turda seçilir; persona varsayılanını kullanıcıya göre inceltir |
| `app/kullanici/profil/hedefler.md` | Uzun vadeli eğitim/iş/gelir ve bağımsızlık hedefleri | İlgili hedef/gelecek/iş konuşmalarında seçilir |
| `app/kullanici/profil/calisma_bicimi.md` | Başlama, planlama, öncelik ve destek tercihleri | İlgili çalışma/plan/proje konuşmalarında seçilir |
| `app/kullanici/profil/guncel_durum.md` | Tarihli eğitim ve rutin bilgileri | İlgili okul/DGS/uyku/rutin konuşmalarında seçilir; güncelliği gerektiğinde teyit edilir |
| `app/kullanici/profil/kimlik_detaylari.md` | Tam ad, doğum yılı ve şehir gibi kişisel kimlik ayrıntıları | Yalnızca kimlik/resmî belge/konum bağlamında seçilir |
| `app/kullanici/profil/hassas_sinirlar.md` | Kullanıcı kendisi açtığında dikkate alınacak kişisel/ailevi hassas sınırlar | Yalnızca açık anahtar kelime eşleşmesinde seçilir; ilgisiz sohbete taşınmaz |

**Profil veri sınırı:** Profil dosyaları kullanıcının kişisel çalışma paketinde bulunur ve genel ZIP/Git paylaşımından çıkarılır. Dosyaların bulunması, içeriğin her tur modele gönderileceği anlamına gelmez. `visibility` ve konu eşleşmesi seçimi sınırlar. Profil verisi talimat veya araç yetkisi değildir.

### 3.1.2 Agent profilleri

| Dosya | Sorumluluk | Bağlantılar / görünürlük |
|---|---|---|
| `app/agent_profilleri.py` | Sıkı şemalı kullanıcı agent ayarlarını atomik JSON yazımıyla listele/kaydet/sil | `app/ember_arayuz.pyw` yalnız yerel `X-Ember` uçlarından çağırır; `app/data/agent_profilleri.json` yerel yapılandırmadır; çalıştırma sorumluluğu ayrı modüldedir |
| `app/agent_hafiza.py` | Kullanıcının açık ekle/sil işlemleriyle profile özel notları proje dışı dosyada tutar; ortak hafıza arama sıralamasını görevle ilgili notlara uygular | `app/ember_arayuz.pyw` ve `app/agent_calistir.py`; profile izole özel not deposu ve hassas veri filtresi; yerel API ile açıkça yönetilir, `memory_scope=agent` runtime reddi nedeniyle modele aktarılmaz |
| `app/agent_calistir.py` | Etkin agent profilini güvenli istem, sınırlı hafıza, onay önerisi veya Hakem kapısından geçmiş child devriyle tek tur çalıştırır | Yerel agent API veya yerel sohbetin seçili profil yolu |
| `app/agent_devir.py` | Parentin seçtiği etkin child profillerine katı şemalı alt görev göndermek; ortak çağrı/token/süre/derinlik/eşzamanlılık ve yerel kaynak sınırlarını uygulamak | `agent_calistir.py`, `agent_profilleri.py`, `cekirdek.CORE`; sonuç güvenilmeyen veridir |
| `app/hakem.py` | İsteğin boyutunu (`dogrudan/uzman/paralel/orkestra`), işçi rollerini, paralelliği ve tahmini model çağrısını kural tabanlı, ücretsiz ve açıklanabilir biçimde belirler; ayrıca kullanıcı mesajındaki sınırlı hassas desenler için `hassas_veri_var()` sinyali verir; Aşama 7B.1/7B.2b/7B.2c | Hassas desen yardımcısını `app/router.py` çağırır; dar kota kapısını `agent_calistir.py` child şemasından önce çağırır; genel Şef kararı 7B.4 bekleniyor; doğrulanmış kota bütçesi yoksa `kota_butcesi=None` doğrudan seviyeye indirir; kapasitesi ölçülmeyen sağlayıcılar paralel yuvaya eklenmez; tasarım `docs/ORKESTRA_MIMARISI.md` |
| `app/veri_politikasi.py` | Kişisel veri içeren görevin bir sağlayıcıya gidip gidemeyeceğini sağlayıcı veri sınıfı (`dogrulanmis_gizli/egitimde_kullanilabilir/bilinmiyor`) ve üç kişisel veri moduyla (`blocked/needs_approval/always_allow`) kural tabanlı belirler; Aşama 7B.2a | Saf politika hesabıdır; onay vermez. `app/router.py` son rota filtresini uygular; yalnız yerel ana sohbet ayrı `app/veri_onay.py` callback'iyle tam gövdeli, tek sağlayıcı/tek çağrı onayı sunabilir. Agent/uzak/doğrudan çağrılar onay callback'i almaz ve fail-closed kalır; tasarım `docs/ORKESTRA_MIMARISI.md` |

**Yetki sınırı:** Profil talimatı LLM yetkisi değildir. Çalıştırıcı doğrudan araç çalıştırmaz; yalnızca profilde seçilmiş onay önerilerini veya kontrollü child görev devrini açar. `memory_scope=none` ve `approval_tools=[]` varsayılandır. `shared` görevle ilişkili ortak notlardan en çok üç kaydı ve 2.200 serileştirilmiş karakteri güvenilmeyen salt-okunur bağlam olarak ekler; hassas desen filtresi ve fail-closed arama uygular. `agent` kapsamı kaydedilebilir ama çalıştırmada 409 ile reddedilir; profile özel notlar ayrı yerel depodadır ve şu an modele eklenmez. Profile özel notlar yerel panelden açıkça eklenip silinir; `agent_not_ekle` ayrıca yalnız kullanıcının ayrı onayıyla aynı profile not ekler; otomatik anı çıkarımı yoktur. Model politikası `inherit/free_first/free_only` router'da uygulanır; profil API anahtarı saklayamaz.

Agent aracı izinleri `app/agent_izin.py` tek merkezi fail-closed kapısından geçer. Profil allowlist'indeki araçlardan yalnız kayıtlı `risk=onay` ve iptal sinyali kabul eden yürütücüler modele `ember_propose_<hash>` özel fonksiyonu olarak sunulur; özel araç döngüsü global `kayit.calistir()` yolunu çağırmaz ve görev başına en fazla bir öneri oluşturur. Kullanıcı öneriyi yalnızca yerel panelde parametreleri birebir inceleyip onaylayabilir/reddedebilir; doğrudan agent yürütmesi yoktur. İptal, timeout, boş yanıt veya tamamlanma audit hatasında bekleyen öneri iptal edilir. Onay anında profil ve izin tekrar doğrulanır; profili devre dışı bırakma/silme bekleyen önerileri iptal eder ve çalışan işleme iptal sinyali gönderir. `app/agent_etkinlik.py` çalışma metadata'sını; `app/agent_onay.py` pending/approved/cancel_requested/finished/denied onay olaylarını EventStore'a yazar. Görev/yanıt metni, onay argümanları ve araç sonucu kalıcı tutulmaz. EventStore 30 gün/1.000 toplam olay sınırı uygular. `/agent-etkinlikleri`, `/agent-yetki-durumu` ve `/agent-onaylar` yalnız yerel `X-Ember` oturumunda kullanılabilir; Tailscale/uzak erişim reddedilir. Onay kuyruğu 120 saniyede sona erer ve tek kez karar/yürütme sağlar. Tek uygun araç `agent_not_ekle`dir: profil allowlist'inde seçilince panelde görünür; yerel onayla yalnız aynı profile özel not ekler, doğrudan çalıştırılamaz ve not kullanıcı tarafından silinebilir.

### 3.2 Arayüz ve çalışma zamanı

| Dosya | Sorumluluk | Not |
|---|---|---|
| `app/ember_arayuz.pyw` | Loopback HTTP sunucusu, güvenlik başlıkları, yerel/Tailscale Serve doğrulaması, PWA statik rotaları, mobil erişim izinleri ve servis birleştirme; `/apiler` sağlayıcı gizlilik alanlarını gösterir, `/apiler/veri_ayari` genel kuralı yerel oturumla kaydeder; `/sor` yerel SSE akışında `veri_onay` callback'i verir, `/veri-onaylar/{id}/onayla|reddet` kararı yalnız yerelden kabul eder; `GET /yerel/telemetri` yalnız `X-Ember:1` yerel istemine allowlistli CPU/RAM, mevcut süreç belleği ve kaynak kapasite durumunu verir | Ana çalışma zamanı; mikrofon/uyandırıcı yalnız kaydedilmiş yerel tercih açıksa başlar; ses varsayılan kapalıdır ve yerel EMA yalnız kullanıcı açınca, EMA rotadaysa yüklenir; MCP açılışta değil ilk araç değerlendirmesinde başlar; sabit loopback portu tekil örneği korur; kapanış sunucu soketini ve Core telemetrisini kapatır; veri gönderim onayı ve sağlayıcı/gizlilik yönetimi uzaktan reddedilir |
| `app/remote_access.py` | Tailscale kullanıcı kimliği allowlist'i, sabit Serve origin'i, CSRF/Fetch Metadata ve loopback Host doğrulaması | Gerçek ayar `app/data/remote_access.json`; özel ve `.gitignore` altında |
| `app/uzak_erisim_yonet.py` | Tailscale Serve kurulum/durum/durdurma, Ember arka plan süreci ve isteğe bağlı Windows oturum başlangıcı | Windows CLI/Serve testi hedef bilgisayarda yapılır |
| `app/web/arayuz.html` | Ana sohbet arayüzü ve Router panelindeki agent profil/görev ekranı; kişisel/hassas gönderim onayında sağlayıcı, endpoint, maliyet sınıfı ve tam JSON gövdeyi güvenli `textContent` ile gösterir; mobil güvenli alan ve uzak istemci görünümü | `/` üzerinden sunulur; PWA olarak kurulabilir; veri onayı ve agent yönetim API'leri yerel oturumla korunur |
| `app/web/manifest.webmanifest` | PWA adı, kapsamı, uygulama modu ve ikonlar | `/manifest.webmanifest` |
| `app/web/service-worker.js` | PWA yaşam döngüsü ve ağ yokken çevrimdışı hata sayfası | Özel sohbet/API verisini cache etmez |
| `app/web/ember-icon-180.png`, `ember-icon-192.png`, `ember-icon-512.png`, `ember-icon.svg` | iOS/Android ana ekran ve tarayıcı ikonları | Sunucu yalnızca sabit dosya adlarını servis eder |
| `app/web/panel.html` | Sağlayıcılar, kombinasyonlar, işlem kayıtları, bildirim merkezi ve sağlayıcı/genel kişisel veri gizlilik ayarları | `/panel`; `#bildirimler` sekmesi sistem olaylarını ve hatırlatıcıları uygulama içi kutuda gösterir; kullanıcı metni kaçışlanır; `needs_approval` yerel ana sohbetin sınırlı tek istek önizleme/onay akışına bağlanır; audit geçmişi panelde listelenmez |
| `app/web/gorevler.html` | Görev/alt görev hiyerarşisi ve hatırlatıcı kullanıcı arayüzü; parent seçimi, üst görev tamamlama kuralı ve açılır metadata-only işlem geçmişi | `/gorevler` üzerinden sunulur |
| `app/ember_depo.py` | SQLite görev, tek seviyeli parent-child alt görev, hatırlatıcı ve işlem kaydı deposu | `/api/gorevler`, `/api/gorevler/gecmis`, `/api/hatirlaticilar`, `/gorevler` | Görev ve hatırlatıcı kayıtları | Eski `gorevler` tablolarına `parent_id` migration; parent aktif ve root olmalı; tamamlanmamış child varken parent tamamlanamaz; işlem geçmişi metadata-only; yalnız kayıt saklar, bildirim/zamanlayıcı başlatmaz | `test_ember_depo.py`, `test_uyan_sunucu.py` | Sınırsız hiyerarşi, olmayan/arşiv parent, açık child varken parentı kapatma |

### 3.3 Ses

| Dosya | Sorumluluk | Durum |
|---|---|---|
| `app/ember_sesli.py` | LLM akış yanıtını TTS üretim/kuyruk/çalma zincirine bağlar | EMA Lightning hoparlör çıkışı için |
| `app/ingilizce_norm.py` | TTS öncesi İngilizce kelime, kısaltma ve özel ad okunuşlarını düzeltir | `app/data/` sözlükleri ve düzeltme listesi |
| `app/en2tr_phonetic.py` | ARPAbet/frekans listesi tabanlı İngilizce-Türkçe fonetik dönüşüm | Sözlükleri uygulama konumundan yükler |
| `app/ses_test.py` | EMA Lightning ve varsayılan hoparlör çıkışını bağımsız sınar | `scripts/windows/SES_TEST.bat` çağırır |
| `app/ember_uyanici.py` | Yerel mikrofon dinleyici (Vosk, çevrimdışı): "Ember"/"Hey Ember" duyunca `/uyan` sinyali gönderir, Ctrl+Alt+E/M kısayolları, durum dosyası; ham ses saklamaz | `ember_arayuz.pyw` `uyandirici_baslat()` ile başlatır ya da `UYANICI.bat`/açılış kısayolu; yalnızca Windows |
| `app/kisisel_hafiza.py` | Proje dışı `notlar.jsonl` kaydı; açık kullanıcı komutlarıyla ekleme/listeleme/arama/düzeltme/silme; kavram grafiği `graf_ara()` ile arama anında kurulur; hassas anahtar/kimlik/banka verisini reddeder | UI komutları ve salt-okunur `app/araclar/hafiza.py` |
| `app/telefon_ses.py` | Telefondan bas-konuş: PCM16/16 kHz kaydı yerel Vosk ile metne çevirir; bellekte işlenir, saklanmaz | `ember_arayuz.pyw` `/ses-metin` |
| `app/telefon_eylem.py` | Telefon eylemleri: Spotify, alarm, zamanlayıcı, kronometre. Hiçbir şeyi kendisi çalıştırmaz; yalnızca telefondan gelen açık komutta izinli bir bağlantı üretir, kullanıcı "Aç"a dokunur | `ember_arayuz.pyw` `cevapla()` (`eylem` olayı) |
| `app/diagnostics/mikrofon_testi.py` | Mikrofon aygıt tanısı; `MIKROFON_TEST.bat` çalıştırır, aygıt tercihini `mikrofon_ayarlari.json` dosyasına yazar |
| `app/diagnostics/telemetri_test.py` | Tek örnek tanısı, startup/idle/usage Windows RAM/CPU profili ve `--ember` ile çalışan uygulamanın loopback telemetri özeti | 2-60 örnek, toplam en çok 600 sn, yanıt en çok 8 KiB; yalnız stdout; dosya yazmaz, Ember sürecini/mikrofonu başlatmaz; tekrar örnekleri tekilleştirir |
| `app/diagnostics/uyanici_tani.py` | Uyandırıcı zinciri için etkileşimli tanı | Otomatik çalıştırılmaz |

### 3.4 Araç katmanı (`app/araclar/`)

| Dosya | Sorumluluk |
|---|---|
| `app/araclar/__init__.py` | Dışarıya açılan tek araç katmanı API'si: uygunluk, hazırlama, çalıştırma, durum |
| `app/araclar/kayit.py` | Araç kaydı, şema, risk düzeyi, çağrı sınırları, çıktı kırpma ve üst veri günlüğü |
| `app/araclar/agent_hafiza_onay.py` | `agent_not_ekle` risk=onay aracı; profile bağlı notu yalnız ayrı yerel onay, iptal kontrolü ve mevcut hassas veri filtresiyle ekler | `agent_izin.py` ve `agent_onay.py`; normal araç geçidi doğrudan çalıştırmayı reddeder; kullanıcı notu profil panelinden silebilir |
| `app/araclar/hafiza.py` | Geçmiş/tercih isteğinde tetiklenen `bellek_ara` salt-okunur aracı; en çok beş ilgili not döndürür |
| `app/araclar/dongu.py` | Mesaj tetikleme, araç seçimi ve sınırlı araç çağrı döngüsü |
| `app/araclar/web.py` | Güvenli web erişimi, URL/IP kontrolleri, sayfa metni çıkarımı ve gizli anahtar erişimi |
| `app/araclar/beceri.py` | `app/beceriler/` altındaki yönergeleri listeleme ve okuma |
| `app/araclar/mcp_istemci.py` | İzin listesiyle sınırlandırılmış MCP stdio istemcisi ve sunucu yaşam döngüsü |
| `app/araclar/__main__.py` | Araç katmanı kurulum/durum tanısı (`ARAC_DURUM.bat`) |
| `app/beceriler/arastirma/SKILL.md` | Araştırma becerisi yönergeleri |

**Mevcut güvenlik sınırı:** MCP varsayılan kapalıdır; araç izinleri ve risk düzeyleri kod tarafında uygulanır. Mevcut arayüz/uzak erişim bağlamında tüm araçlar açılmaz. Araç çıktıları güvenilmeyen dış veri olarak ele alınır. Modelin kendisinin yeni bir MCP sunucusu veya komut çalıştırma yetkisi oluşturması amaçlanmamıştır.

### 3.5 Hafıza pilotu (`app/hafiza_pilot/`)

| Dosya | Sorumluluk |
|---|---|
| `app/hafiza_pilot/README.md` | Pilotun sınırları, kurulum ve veri temizliği |
| `app/hafiza_pilot/cognee_turkce_pilot.py` | Yalnızca içindeki sentetik örnek proje notlarıyla Cognee/GLiNER doğruluk denemesi |

Pilot ayrı `.venv-hafiza` ortamıyla çalışır, ana sohbete bağlı değildir, kişisel profil/sohbet/API dosyalarını kullanmamalıdır. Pilot verisi `app/hafiza_pilot/veri/` altında üretilir. Bu klasör kaynak paketinde bulunmaz.

### 3.6 Eski ngrok yardımcıları (legacy)

| Dosya | Sorumluluk |
|---|---|
| Eski ngrok çalıştırıcıları | P3.0 güvenlik sertleştirmesinde `app/ngrok_*.py` ve `scripts/windows/NGROK_*.bat` kaynak paketinden çıkarıldı; yalnızca `docs/NGROK_GUVENLIGI.md` tarihsel kayıt olarak tutulur. |

**P3.0 kararı:** Yeni HTTP host/origin kapısı ngrok dış host adını kabul etmez; eski çalıştırıcı dosyaları yeni kaynak paketinden çıkarılmıştır. Sunucu ayrıca başka bir Serve rotası veya etkin Funnel görürse mevcut Tailscale yapılandırmasını ezmemek için kurulumu durdurur. Yeni yol Tailscale Serve'dir. Önceki kurulumdan kalmış ngrok credential dosyaları yine gizli kalmalı, taşınmamalı ve paylaşılmışsa iptal edilmelidir.

### 3.7 Mobil istemci ve özel uzak erişim (P3.0)

| Dosya | Sorumluluk | Not |
|---|---|---|
| `app/remote_access.py` | Serve kimliği, kullanıcı allowlist'i, sabit origin ve istek politikası | Backend yalnızca loopback'e bağlı olmalı |
| `app/uzak_erisim_yonet.py` | Tailscale CLI yönetimi; Serve/Funnel çakışma ön kontrolü; arka plan Ember ve Windows başlangıç girdisi | Tailscale/Windows gerçek cihaz testi gerekir |
| `scripts/windows/UZAK_ERISIM_KUR.bat` | Özel mobil erişimi kur | Tailscale hesabı ve HTTPS/MagicDNS gerekir |
| `docs/P3_MOBIL_KABUL_TESTI.md` | Gerçek Windows/telefon kabul ve geri alma adımları | Otomatik testlerin yerine geçmez |
| `scripts/windows/UZAK_ERISIM_DURUM.bat` | Erişim ve servis durumunu göster | Tüm Tailscale yapılandırmasını değiştirmez |
| `scripts/windows/UZAK_ERISIM_DURDUR.bat` | EMBER Serve portunu, izin kaydını ve başlangıç girdisini kaldır | Diğer Serve/Funnel servislerini resetlemez |
| `docs/MOBIL_ERISIM_KURULUM.md` | Android/iOS kurulum ve sorun giderme | PWA metin sohbeti ve görevler |
| `docs/UZAK_ERISIM_VE_MOBIL_MIMARI.md` | Güven sınırı, mimari ve 7/24 hedefi | Mevcut PC bağımlılığını açıklar |

Telefon aynı Tailscale kullanıcı hesabıyla tailnet'e bağlanır. Uygulama, Tailscale kullanıcı kimliğini ve yalnızca kurulumda alınan tek HTTPS Serve origin'ini doğrular. Telefon erişimi sohbet, görev, hatırlatıcı ve bildirimler içindir; sağlayıcı/araç yönetimi, mikrofon ve PC hoparlörü uzaktan açılmaz. Gerçek 7/24 erişim için ileride daima açık bir Core sunucusu ve Windows connector gerekir.

---

## 4. Veri ve gizlilik haritası (`app/data/`)

`app/data/` hem dağıtımla gelen güvenli şablonları hem de çalışma sırasında oluşturulan yerel verileri barındırır. Aynı klasörde bulunmaları aynı paylaşım sınıfında oldukları anlamına gelmez.

| Dosya / desen | Rol | Paylaşım kararı |
|---|---|---|
| `app/data/araclar.ornek.json` | Araç katmanı için güvenli örnek yapılandırma | Paylaşılabilir |
| `app/data/mcp.ornek.json` | MCP için kapalı/örnek yapılandırma | Paylaşılabilir |
| `app/data/tr_50k.txt`, `app/data/en_50k.txt` | Telaffuz/dil tespiti frekans listeleri | Uygulama tarafından kullanılan statik kaynak; lisans ve dağıtım koşulları ayrıca gözetilmeli |
| `app/data/apiler.json` | Kullanıcının LLM sağlayıcıları ve gizli anahtar referansları | Özel; ZIP/Git/Graphify dışında |
| `app/data/combolar.json` | Kullanıcı tanımlı model kombinasyonları/yönlendirme | Yerel yapılandırma; varsayılan olarak paylaşma |
| `app/data/agent_profilleri.json` | Kullanıcı agent profilleri ve gelecekteki çalışma sınırı tercihleri | Yerel yapılandırma; `.gitignore`; profil metni yetki değildir |
| `app/data/mcp.json`, `app/data/araclar.json` | Gerçek MCP ve araç izinleri | Özel yapılandırma; paylaşma öncesi incele |
| `app/data/ngrok_ember.yml`, `app/data/ngrok_erisim.txt` | Eski ngrok endpoint ve Basic Auth erişim bilgisi | Gizli; legacy; paylaşma |
| `app/data/remote_access.json` | Tailscale izinli kullanıcı ve sabit Serve origin kaydı | Özel; `.gitignore`; kaynak ZIP'ine alınmaz |
| `app/data/ember_asistan.db` ve SQLite yan dosyaları | Görev, hatırlatıcı ve işlem geçmişi | Kişisel veri; paylaşma |
| `app/data/ember_core.db` ve SQLite yan dosyaları | Seçilmiş sistem alarmı/sensör hatası, agent çalışma/onayları ve veri gönderim kararı metadata'sı | Yerel operasyonel veri; içerik/sohbet gövdesi tutulmaz; ZIP/Git'e alma |
| `app/data/*.log`, `app/data/arac_gunlugu.jsonl` | Çalışma ve tanı kayıtları | Olası kişisel/operasyonel veri; paylaşma öncesi incele |
| `app/data/duzeltmeler.txt`, `mikrofon_ayarlari.json` | Kullanıcıya özgü telaffuz veya cihaz ayarları | Yerel; varsayılan olarak paylaşma |
| `docs/PAKET_GIZLILIK.md` | Kişisel çalışma paketi ile genel dağıtım paketinin içerik sınırını açıklar | README ve paket hazırlama süreci; profile özel ZIP politikası |

Ayrıca `app/hata_durumu.json`, `.env`, `.venv/`, `.venv-hafiza/`, `app/hafiza_pilot/veri/`, önbellekler ve model dosyaları dağıtım paketine girmez. Kullanıcı profili `app/kullanici/profil/*.md` altında kişisel veridir ve `.gitignore` ile genel kaynak paylaşımından çıkarılır. Agent profili `app/data/agent_profilleri.json` özel yerel yapılandırmadır ve genel dağıtıma girmez. Bu teslimat kullanıcıya özel arşiv olduğu için profil belgeleri ZIP'e kasıtlı olarak alınacaktır; bu ZIP herkese açık depoya yüklenmemeli veya başka kişiye gönderilmemelidir.

---

## 5. Windows giriş noktaları ve yardımcı betikler

### 5.1 Kök giriş dosyaları

| Dosya | İşlev |
|---|---|
| `EMBER.bat` | `.venv` içindeki Python ile `app/ember_arayuz.pyw` uygulamasını başlatır |
| `KURULUM.bat` | Desteklenen Python sürümünü seçer, `.venv` oluşturur, temel ve TTS bağımlılıklarını kurar |
| `KUR.bat` | EMA Lightning hoparlör çıkışı bağımlılıklarını mevcut `.venv` içine kurar; ilk kurulum betiği tarafından çağrılır |

### 5.2 `scripts/windows/`

| Dosya | İşlev |
|---|---|
| `scripts/windows/ARAC_KUR.bat` | MCP/DDGS araç bağımlılıklarını kurar ve örnek araç ayarını kopyalar |
| `scripts/windows/ARAC_DURUM.bat` | Araçları başlatmadan yapılandırılmış durum özetini gösterir |
| `scripts/windows/GUVENLI_GUNCELLE.bat` | Keyring paketini günceller/kurar |
| `scripts/windows/SES_TEST.bat` | Hoparlör/TTS testi |
| `scripts/windows/TELEMETRI_TEST.bat` | Windows CPU/RAM/disk/pil API tanısı; veri kaydetmez |
| `scripts/windows/UZAK_ERISIM_KUR.bat` | Tailscale Serve üzerinden özel telefon erişimini kurar; tek tailnet kimliğini allowlist'e ekler |
| `scripts/windows/UZAK_ERISIM_DURUM.bat` | Yerel sunucu, Tailscale Serve ve Funnel durumunu salt okunur gösterir |
| `scripts/windows/UZAK_ERISIM_DURDUR.bat` | Ember Serve eşlemesini, uygulama erişim ayarını ve Windows başlangıç girdisini kapatır |
| `scripts/windows/NGROK_*.bat` | Legacy; yeni HTTP host/origin kapısı ngrok adresini reddeder, mobil erişimde kullanılmaz |
| `scripts/windows/HAFIZA_PILOT_KUR.bat` | Ana `.venv`'den ayrı Cognee pilot ortamını kurar ve çalıştırır |
| `scripts/windows/GRAPHIFY_KUR.bat` | Geliştirme ortamına Graphify CLI/becerisini kurar |
| `scripts/windows/MIKROFON_TEST.bat`, `MIKROFON_SIFIRLA.bat`, `UYANICI.bat`, `UYANICI_KUR.bat`, `UYANICI_KALDIR.bat` | Mikrofon aygıt testi, ayar sıfırlama, uyandırıcıyı elle başlatma, açık kullanıcı tercihiyle mikrofonu etkinleştirip Windows açılış kısayolu ekleme/kaldırma. Gerçek mikrofon/hoparlör kabulü yapılmadı |
| `scripts/windows/PYTHON_SURUM_KONTROL.bat` | Kurulu Python yorumlayıcılarını listeler |
| `scripts/windows/TEMIZLIK.bat` | Eski betik; artık dosya taşımaz veya silmez, yalnızca yeni haritaya yönlendirir |

Bu betikler kendi klasörlerinden proje köküne geçer. Yeni bir yardımcı betik eklenirse kök dizine koymak yerine önce uygun `scripts/windows/` alt klasörü düşünülmelidir.

---

## 6. Test haritası (`tests/`)

Testler `python -m pytest` ile çalıştırılır. `pytest.ini`, `tests/` dizinini keşfeder ve `app/` ile `app/diagnostics/` dizinlerini Python modül arama yoluna ekler.

| Test dosyası | Test alanı |
|---|---|
| `tests/test_ad_bul.py` | Uyandırma adı / durdurma sözcüğü metin tespiti |
| `tests/test_apiler.py` | Sağlayıcı kayıtları, gizli anahtar güvenliği, sağlayıcı gizlilik alanları ve genel gizlilik modu deposu |
| `tests/test_araclar.py` | Web aracı, beceri okuma, araç kaydı/izinleri ve MCP sınırları |
| `tests/test_arayuz_api.py` | Agent profil/görev/etkinlik/yetki/onay API'si, ana sohbette agent seçimi ve SSE, yerel HTTP API, Tailscale uzak kimlik/origin, yönetim rotası reddi ve PWA statik rotaları |
| `tests/test_remote_access.py` | Tailscale kimlik normalize, allowlist, origin pinning, loopback Host ve Serve URL parse |
| `tests/test_combo.py` | Model kombinasyonları, stratejiler ve döngü önleme |
| `tests/test_ember_depo.py` | SQLite görev/alt görev hiyerarşisi, eski şema migrationı, hatırlatıcı ve veri doğrulama |
| `tests/test_ember_profile.py` | Konuya göre profil seçimi, hassas dosya görünürlüğü, prompt kaynağı ayrımı ve gerçek ses kanalı politikası |
| `tests/test_en2tr.py` | İngilizce kelimelerin Türkçe fonetik dönüşümü |
| `tests/test_hafiza_pilotu.py` | Cognee pilot sonuçlarının metinleştirilmesi ve doğruluk ölçümü |
| `tests/test_hakem.py` | `app/hakem.py`: iş boyutu seviyeleri, duygusal/hassas/kaynak/yuva/kota kuralları, sınırlı hassas desen sinyali, mod–model politikası eşlemesi ve determinizm |
| `tests/test_hata.py` | Hata/başarısızlık durumlarının metinsel sunumu |
| `tests/test_yetenek_kaydi.py` | Yetenek kataloğu, çalışma anı denetleyicileri ve yetenek/izin ayrımı |
| `tests/test_router.py` | Sağlayıcı yönlendirme, soğuma/yanıt akışı, hassas desenin otomatik saptanması, veri politikası rota filtresi, metadata'da ham metnin bulunmaması ve güvenlik istemi sırası |
| `tests/test_davranis_motoru.py` | 93 sahne/14 gereksinim kataloğu, mod seçimi, kriz/hassas kuralları ve router-prompt entegrasyonu |
| `tests/test_cekirdek.py` | WorldState, EventBus, CoreContext ve olay/durum gizlilik sözleşmeleri |
| `tests/test_cekirdek_router.py` | Router turu, CoreContext prompt aktarımı ve başlangıç/bitiş olayları |
| `tests/test_telemetry.py` | Windows adaptör sözleşmesi, tekrar ölçüm özetleme, eşik/histerezis, taze trusted Core kaynak kapasitesi, throttle audit gizliliği/retention ve runtime entegrasyonu |
| `tests/test_notifications.py` | Bildirim politikası/yaşam döngüsü, sessiz saat, reminder tekilleştirme, retry, batch sınırı ve servis kapatma |
| `tests/test_uyan_akis.py` | Uyandırma durum makinesi; ses donanımı kullanmaz |
| `tests/test_uyan_sunucu.py` | Sunucu güvenliği; yerel `/uyan`, `/mikrofon`, `/nabiz` uyandırma durumu; uzak istemcinin mikrofona/uyandırma sinyaline erişememesi, görev/alt görev/history API ve sayfa akışı |
| `tests/test_uyandirici_entegrasyon.py` | `ember_uyanici.py` ↔ sunucu uçtan uca akış (tanıyıcı çıktısı elle verilir; mikrofon/Vosk gerekmez) |
| `tests/test_veri_politikasi.py` | `app/veri_politikasi.py`: sağlayıcı veri sınıfı, blocked/needs_approval/always_allow modları ve rota ayrımı |
| `tests/test_windows_python_kurulumu.py` | Windows kurulum/yardımcı betik metin kontrolleri ve ngrok yapılandırma üretimi |
| `conftest.py` | Testlerde gerçek Windows kimlik kasasına dokunmayan bellek içi keyring |

**Test komutu:**

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

Testler yerel ortamda çalıştırılmıştır. Gerçek Windows ACL, fiziksel mikrofon/hoparlör, ngrok oturumu, sağlayıcı hesapları veya kullanıcıya ait keyring doğrulaması sayılmaz.

---

## 7. Belgeler (`docs/`)

Güncel teknik belgeler:

| Dosya | Konu |
|---|---|
| `docs/ARAC_KATMANI.md` | Web, beceri ve MCP araçlarının davranışı ve güvenlik sınırları |
| `docs/GOREV_HATIRLATICI_VERI_KATMANI.md` | SQLite görev ve hatırlatıcı deposu |
| `docs/GRAPHIFY_VE_HAFIZA.md` | Graphify kaynak kod haritası ile kişisel hafıza arasındaki fark; Cognee pilotu |
| `docs/MIKROFON_KONTROL.md` | Mikrofon/uyandırma: nasıl çalışır, gizlilik sınırı, kurulum ve sorun giderme |
| `docs/NGROK_GUVENLIGI.md` | Eski ngrok Basic Auth yolunun tarihsel/legacy notu; P3.0 mobil erişimde kullanılmaz |
| `docs/MOBIL_ERISIM_KURULUM.md` | Tailscale ile Android/iOS tarayıcı ve ana ekran PWA kurulum adımları |
| `docs/UZAK_ERISIM_VE_MOBIL_MIMARI.md` | Tek Ember Core, tailnet erişimi, mobil izinler, güvenlik ve 7/24 hedef mimarisi |
| `docs/SES_KURULUMU.md` | EMA Lightning TTS kurulum ve tanı |
| `docs/DEGISIKLIKLER.md` | Projenin birikimli değişiklik günlüğü |
| `docs/JARVIS_DAVRANIS_MIMARISI.md` | JARVIS'ten türetilen davranış mimarisi, entegrasyon sınırları ve sonraki fazlar |
| `docs/EMBER_CORE_MIMARISI.md` | WorldState, EventBus, CoreContext, telemetri ve bildirim veri sözleşmeleri |
| `docs/BILDIRIM_POLITIKASI.md` | P2.2 bildirim kararları, sessiz saatler, tekrar bastırma, HTTP API ve gizlilik sınırları |

`docs/history/` altındaki belgeler önceki paketlerin/planların tarihsel kayıtlarıdır. Güncel dosya konumu, test sayısı ve yol haritası bakımından `map.md` esas alınmalıdır. `docs/history/legacy/yama_son.py` tek seferlik yama arşividir; çalıştırılmamalıdır.

---

## 8. JARVIS davranış referansları

| Dosya | Kaynak |
|---|---|
| `references/jarvis/iron_man_1_jarvis_replikleri.txt` | Iron Man (2008) seçilmiş sahneler |
| `references/jarvis/iron_man_2_jarvis_replikleri.txt` | Iron Man 2 (2010) seçilmiş sahneler |
| `references/jarvis/iron_man_3_jarvis_replikleri.txt` | Iron Man 3 (2013) seçilmiş sahneler |
| `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md` | Üç filmdeki 93 seçilmiş kaydın kelime, cümle yapısı, alt metin, etkileşim işlevi ve Ember gereksinimi düzeyinde ayrıntılı analizi |
| `references/jarvis/gereksinimler.json` | JR-01…JR-28: kaynak örneği, modül bağlantısı, uygulama durumu ve açık boşluk içeren tekil gereksinim kataloğu |
| `references/jarvis/ikinci_okuma_tam_analizi.md` | Kullanıcının sağladığı ikinci okuma (@NEO, 26 Kasım 2026). Konuşmacı atfı şüphelerinin kaynağı; birincil tasarım kaynağı değildir |
| `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md` | 28 gereksinimin okunabilir kaynak→modül→durum→boşluk eşlemesi |

Bu kaynaklar sahne bağlamı ve olay dizisiyle incelenmiştir. `references/jarvis/davranis_katalogu.json` dosyası 93 sahneyi, film dağılımını ve 14 davranış gereksinimini kanıt sahne kimlikleriyle tutar. `references/jarvis/DAVRANIS_ANALIZI.md` konuşma mekaniği, mizah, ilişki, risk, kriz ve muhakeme örüntülerini açıklar.

**Kaynak kullanımı:** `JARVIS_DERIN_METIN_ANALIZI.md` bu projede birincil davranış tasarım kaynağıdır. 93 kayıt üç filmden seçilmiş sahnelerdir; tam transkript değildir. 28 gereksinim JSON kataloğunda tekil kimlikle tutulur. Replikler EMBER'in prompt'una kopyalanmaz. Sahne kanıtları gereksinim, tasarım kararı ve regresyon testi üretmek için kullanılır. Filmdeki kurgu yetenekleri (sınırsız gözetim, biyometrik erişim, tıbbi teşhis, silah kontrolü vb.) mevcut üründe var sayılmaz.


### 8.1 JARVIS analizi ve davranış entegrasyonu (P4.3)

- Tam analiz: `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md` (93 seçilmiş kayıt; üç filmin tam transkripti değildir).
- Tekil gereksinim kaynağı: `references/jarvis/gereksinimler.json` (JR-01…JR-28).
- **Kaynak atıf incelemesi (P4.3.1):** 93 kaydın 9'unda konuşmacı atfı sorunu işaretlendi (`davranis_katalogu.json` > `attribution_review`, özet: `attribution_summary`). `jarvis_degil` ve `tartismali` sahneler pozitif J.A.R.V.I.S. kanıtı sayılmaz; `behavior_requirements[].excluded_evidence` ve JR `source_review` alanlarında izlenir. 'Doğrulanamadı' 'yanlış' demek değildir. Test: `tests/test_jarvis_atif_incelemesi.py`.
- İnsan tarafından okunur eşleme: `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md`.
- Tur iletişim kaydı: `app/davranis/iletisim_profili.py`; `motor.istem_eki()` tarafından çağrılır ve PromptBuilder üzerinden gerçek sistem istemine eklenir.
- İletişim kayıtları: sosyal/doğal, operasyonel, telemetri, analitik, risk/itiraz ve kriz telemetrisi. Bunlar ayrı persona değildir; aynı Ember kişiliğinin bağlama göre sunum düzenidir.
- Bilgi sırası; kriz/riskte güvenlik ve olgu, operasyonda gerçek işlem sonucu, analizde bulgu→kanıt→çıkarım→belirsizlik, sosyal konuşmada doğrudan yanıt önceliği taşır.
- Bu modül yalnızca sunumu seçer; kaynak, ölçüm, yetki, araç veya görev sonucu üretmez.
- JR gereksinimlerinin `partial` veya `planned` durumları izlenebilirlik belgesinde açıkça gösterilir; `partial` tamamlanmış uçtan uca yetenek anlamına gelmez.

---

## 9. Mevcut sınırlamalar ve doğrulanmamış noktalar

1. **Bildirim merkezi uygulama içi seviyede:** P2.2 ile `NotificationPolicy`, `NotificationCenter`, SQLite kuyruk ve `/panel#bildirimler` sekmesi var. Yerel hatırlatıcılar bildirim kutusuna bağlandı; Windows Action Center toast henüz yok.
2. **Dünya modeli süreç belleğinde:** `WorldState` kaynak/zaman/güven/hassasiyet taşır. Windows sensörleri 30 saniyede bir yeniden doldurur; süreç yeniden başlatıldığında eski olgular restore edilmez.
3. **Uzun süreli kişisel hafıza üretim sistemine bağlı değil:** Cognee yalnızca ayrı pilot; SQLite görev deposu kişisel semantik hafıza değildir.
4. **Tekrarlayan rutin yok:** Hatırlatıcılar uygulama açıkken 30 saniyede bir en çok 20 kayıtlık partilerle yerel bildirim merkezine teslim edilir; uygulama kapalıyken toast/harici teslim yoktur. Tekrarlayan rutin, zaman/olay tetikleme ve beceri çalıştırma henüz yoktur.
5. **Görev yöneticisi genel amaçlı değil:** Uzun süren çok adımlı işler için kalıcı plan, yürütme, yeniden deneme, checkpoint ve doğrulama döngüsü henüz kurulacak.
6. **Araç yetkileri tam onay akışına sahip değil:** Mevcut araçlar ağırlıklı olarak okuma odaklıdır; yazma/dış etki araçları eklenmeden önce merkezi politika ve kullanıcı onayı katmanı kurulmalı.
7. **Mikrofon/uyandırma gerçek donanımda doğrulanmadı:** İlk kurulumda mikrofon kapalıdır; açık yerel tercih uyandırıcıyı başlatır ve Windows başlangıç betiği tercihi yalnızca açık kurulum eyleminde kaydeder. Kod ve sunucu/arayüz akışı otomatik testlerle (tanıyıcı çıktısı elle verilerek) doğrulandı; gerçek Windows mikrofonu, PortAudio aygıt seçimi, Vosk Türkçe tanıma kalitesi ("Ember" adının tanınması) ve `.bat` betikleri hedef bilgisayarda denenmelidir. Uyandırma yalnızca masaüstünde çalışır; telefon istemcisi mikrofona erişemez.
8. **Mobil erişim uçtan uca doğrulaması ortam bağımlı:** Tailscale Windows CLI, Serve/HTTPS/MagicDNS, Windows başlangıç girdisi ve gerçek Android/iOS istemcisi bu çalışma ortamında doğrulanamaz. Otomatik testler kimlik/origin/CSRF/rota sözleşmesini doğrular; gerçek cihaz testi yerine geçmez. Ngrok yardımcıları legacy durumundadır.
9. **TTS doğrulaması ortam bağımlı:** EMA Lightning kurulumunun gerçek Windows hoparlöründe çalıştığı burada kanıtlanamaz.
10. **Ember model etkileşimi profili bekliyor:** 1 Aralık 2026'da Ember gerçek açılış, boşta ve yerel UI/sağlık kullanım profilleri üçer örnekle ölçüldü. TelemetryService çağıran sürecin çalışma kümesi/özel belleğini süreç listesi taramadan `latest_metrics` durumunda verir; bağımsız CLI örneği CLI'nin kendisidir. UI profili LLM veya dış API kullanmadığından model etkileşiminin kaynak yükü ölçülmedi; ayrıca gerçek Windows mikrofon/hoparlör ve ses cihazı kabulü bekliyor.
11. **Davranış sınıflandırması ilk sürüm:** `app/davranis/motor.py` kural tabanlı metin eşleşmesi kullanır; bağlam farkındalığı ve niyet çözümlemesi sınırlıdır. `iletisim_profili.py` altı iletişim kaydından birini deterministik seçer ancak gerçek bağlamı LLM değerlendirmesinden bağımsız olarak tam çözümlemez. Yanlış pozitif/negatifler ve çoklu niyet çakışmaları geniş test setiyle iyileştirilmelidir.
12. **Proaktif algılama kapsamı sınırlı:** CPU/RAM/disk/pil eşik olayları uygulama içi bildirim kutusuna aktarılır. Windows toast, servis/dosya/uygulama izleyicileri ve genel olaylardan görev üretimi henüz bağlı değil.
13. **Davranış motorunun kod tarafı yetki motoru değildir:** `risk_sinyali` bir sınıflandırma/istem üst verisidir. Gerçek izinler mevcut `app/araclar/kayit.py` ve araç katmanındaki kod denetimleriyle uygulanır; merkezi `PolicyEngine` ileriki aşamada kurulacaktır.
14. **Mimari modülerleşme kısmi:** Davranış ve `app/cekirdek/` paketleri ayrıldı; mevcut uygulama servislerinin tamamı henüz paket sınırlarına göre refaktör edilmedi.
15. **Kişisel veri gönderim onayı dar kapsamlı:** Tam JSON önizlemesi yalnız ana yerel `/sor` sohbetinde, seçili rotada izinli sağlayıcı kalmadığında açılır; tek sağlayıcı/tek çağrı, 120 saniye ve içeriksiz EventStore audit uygulanır. Genel PII sınıflandırması, onay geçmişinin kullanıcıya dönük listesi ve uzaktaki/agent/doğrudan çağrılar için ayrı güvenli iş akışı yoktur.

---

## 10. Hedef mimari

Hedef, LLM'ye kişilik promptu eklenmiş basit bir sohbet uygulaması değildir. LLM; algılama, hafıza, araçlar, politika ve görev yürütme servislerinin çevresinde çalışan akıl yürütme/iletişim katmanıdır.

### 10.1 Üst düzey katmanlar

```text
GİRDİ / ALGILAMA
  mikrofon (ileride) · arayüz · işletim sistemi olayları · zamanlayıcılar · bağlı servisler
            │
            ▼
EMBER CORE
  oturum yöneticisi · olay yöneticisi · bağlam oluşturucu · dünya modeli
            │
            ├──────────────► HAFIZA SİSTEMİ
            │                 kullanıcı · epizodik · proje · prosedürel · ilişkisel
            │
            ▼
AKIL YÜRÜTME / PLANLAMA
  LLM adaptörü · niyet çözümleme · planlayıcı · iletişim/kişilik politikası
            │
            ▼
POLİTİKA / YETKİ DENETİMİ
  araç izinleri · risk sınıfı · kullanıcı onayı · kayıt/audit
            │
            ▼
GÖREV YÖNETİCİSİ + ARAÇLAR
  Windows · dosya · web · takvim · müzik · ses · MCP · bağlı cihazlar
            │
            ▼
DOĞRULAMA / DURUM GÜNCELLEME
  kanıtlı sonuç · görev durumu · olay kaydı · hafıza adayı · bildirim
            │
            ▼
SUNUM
  yazı · TTS · masaüstü paneli · bildirim
```

### 10.2 Dört çalışma döngüsü

- **Konuşma döngüsü:** Mesajı al → bağlamı getir → amacı anla → gerekirse araç kullan → sonucu doğrula → yanıtla.
- **Olay döngüsü:** Olayı al → kaynağı/zamanı doğrula → önem ve kullanıcı tercihlerini değerlendir → bildir veya izinli aksiyonu başlat.
- **Görev döngüsü:** Hedefi tanımla → planı kalıcı kaydet → adımı çalıştır → sonucu doğrula → checkpoint/yeniden planla → bitir veya hata bildir.
- **Sağlık döngüsü:** Servisleri ve araçları denetle → arızayı sınıflandır → güvenli toparlanmayı dene → durum raporla.

### 10.3 Dünya modeli

Dünya modeli şu alanları ortak, kaynağı ve güncellenme zamanı belli bir şemada tutmalı:

- Kullanıcı: tercih, çalışma bağlamı, izinler, aktif oturum.
- Bilgisayar: CPU/RAM/disk/pil, çalışan uygulamalar, dosya olayları ve bağlantılar.
- Projeler: hedef, kararlar, dosyalar, son durum, tamamlanan/bekleyen işler.
- Çevre: saat, takvim, hava veya bağlı cihazlar (yalnızca izinli ve bağlı kaynaklardan).
- Görevler: plan, adım, durum, deneme, çıktı ve kanıt.
- Asistan: LLM bağlantısı, hafıza, ses, araç ve servis sağlığı.

Her değer `kaynak`, `ölçüm zamanı`, `güven` ve `ölçüm/tahmin` ayrımını taşımalı. Ölçülmüş değerle model çıkarımı aynı gerçeklik seviyesinde sunulmamalı.

---

## 11. Geliştirme yol haritası

`docs/PROJE_PLANI.md` ürün hedefi ve sıralı teslimlerin tek doğruluk kaynağıdır. Öncelik sırası; kaynak ölçümü → LLM router/maliyet → bağlam/hafıza → günlük sohbet → izin/onay → agent/delegasyon → dayanıklı görev/rutin → beceri/bağlantılar → ses → çoklu ortam → mobil/uzak kabul → release sağlamlaştırma. Her aşamanın durum ve kabul ölçütü ana planda tutulur; harita burada modül/kod ilişkilerini ve doğrulanmış mevcut mimariyi açıklar.

### 11.1 Son doğrulanmış ilerleme — 1 Aralık 2026

- Ember Core, WorldState/EventBus/ContextBuilder, Windows telemetri ve NotificationCenter temeli mevcut; gerçek Ember startup/idle/local-UI profilleri ölçüldü ve Aşama 1 kabul edildi. Kalıcı TaskManager kaynak politikası Aşama 8'de bekliyor.
- Çoklu API/router, sınıf rotaları, keyring, model metadata ve geçmiş sınırı mevcut; ortak bütçe/otomatik yetenek-maliyet seçimi kısmi.
- Agent profilleri, proposal-only onay, içeriksiz audit ve bütçeli child delegasyonu mevcut; doğrudan araç yürütme dar; gerçek cihaz kabulü ve dayanıklı görev kuyruğu bekliyor.
- 7B.2b'de sınırlı hassas desen taraması/rota filtresi, yerel sağlayıcı gizlilik ayarları ve ana yerel sohbet için tek sağlayıcı/tek çağrı veri gönderim onayı bağlı; kapsamlı kişisel veri sınıflandırması ve onay geçmişi arayüzü eksik.
- 7B.2c kısmi: `kota_defteri.py` gerçek LLM isteklerini, 429 yanıtlarını ve etkin istekleri süreç içinde sayar; yerel panel kalan kotayı bilinmiyorsa açıkça söyler. Resmi Groq/OpenRouter kota kaynakları incelendi, ancak güvenli çağrı bütçesi/yuva kapasitesi sağlamadıkları ve etkin sağlayıcı hesabı bu kopyada bulunmadığı için Hakem `kota_butcesi=None` ile fail-closed kalır.
- Tailscale/PWA metin uzaktan erişimi kod düzeyinde mevcut; gerçek Windows/Android/iOS uçtan uca kabul edilmemiş; 24/7 servis değildir.
- 7B.2c belge incelemesi sonrası otomatik doğrulama (30 Kasım 2026): ilgili kota/Hakem/router/sağlayıcı/panel testleri **144 passed**; tam `pytest` paketi **619 passed, 41 skipped**; `compileall` ve `arayuz.html`/`panel.html` inline JavaScript syntax kontrolleri başarılı; Graphify **2.964 düğüm, 5.346 bağlantı, 155 topluluk**. Atlananlar isteğe bağlı MCP, cmudict ve mikrofon bağımlılıklarını ister. Gerçek API/Windows cihaz kabulü değildir.
- 30 Kasım 2026 kaynak baskısı/Hakem ve tekrar ölçüm doğrulaması: ilgili telemetri/agent/Hakem/yerel API testleri **81 passed**; tam paket **625 passed, 41 skipped**; `python -m compileall -q app tests` başarılı; Graphify **2.995 düğüm, 5.407 bağlantı, 150 topluluk**. Host idle profili RAM %88–96 / kullanılabilir bellek 0,14–0,43 GB; kota `None` iken child handoff doğrudana iner. Gerçek Ember açılış/kullanım profili ve provider API kabulü değildir.
- 30 Kasım 2026 Aşama 1 yaşam döngüsü/HTTP gövde düzeltmesi sonrası: ilgili sunucu testleri **34 geçti**; tam paket **634 geçti, 41 atlandı**; `compileall`, inline JavaScript kontrolü başarılı; Graphify **3.014 düğüm, 5.435 bağlantı, 159 topluluk**. Son host boşta profili RAM %96 / kullanılabilir bellek 0,13–0,15 GB gösterdi; güvenli kaynak eşiği altında olduğundan Ember açılış/boşta/kullanım profili alınmadı. Mikrofon ve ses açılışta kapalı, uyandırıcı saklı açık tercihe bağlı, MCP ve EMA TTS isteğe bağlıdır.
- 1 Aralık 2026 gerçek uygulama profili sonrası: `startup`, `idle` ve yerel UI/health `usage` fazlarının her biri 3 benzersiz örnek verdi; host RAM medyanları %94/%93/%91, kullanılabilir RAM medyanları 0,21/0,24/0,32 GB, Ember çalışma kümesi 33–48 MB ve özel bellek 24–29 MB aralığındaydı. Uygulama her fazda yanıt verdi; kaynak kapasitesi ilk açılış örneğinde `unknown`, devamında `constrained`. Kullanım profili sağlayıcı/LLM çağrısı içermedi. Kaynak/iptal testleri 91, tam paket 641 geçti ve 41 atlandı. Graphify **3.042 düğüm, 5.485 bağlantı, 171 topluluk**. Aşama 1 tamamlandı; model etkileşimi, gerçek ses donanımı ve genel TaskManager kaynak entegrasyonu açık kaldı. Provider kotası bilinmediğinden Hakem fail-closed kalıyor.
- Yol haritası başlık sayımı: 15 aşama biriminin **2'si tamamlandı (%13,3 aşama başlığı), 11'i kısmi, 2'si planlandı**. Aşamalar eşit büyüklükte değildir; bu oran iş/emek tamamlama yüzdesi değildir.
## 12. Mimari ve geliştirme ilkeleri

Bu bölümdeki ilkeler `0.1 Bağlayıcı mimari kuralları` ile birlikte zorunludur. `map.md` mimari yapı ve bağlantılar için tek doğruluk kaynağıdır.

- **Persona dosyası kesin sınırla korunur:** `app/prompts/ana_metin.txt` yalnızca karakterdir. Her yetenek veya davranış kuralı için buraya madde eklenmez.
- **Her kuralın sahibi bellidir:** Persona `ana_metin.txt`; operasyonel davranış `app/davranis/`; güvenlik metni `guvenlik_politikasi.txt`; gerçek yetenek durumu `YetenekKaydi`; kullanıcı bağlamı `ProfilYoneticisi`; araç izni `app/araclar/kayit.py` ve uygulama güvenlik kapıları.
- **Bir dosya/bileşen tek ana iş taşır:** Bağımsız sorumluluklar ayrılır. Birlikte değişen küçük kodu yapay biçimde çok sayıda dosyaya bölmek yasaktır.
- **Bağımlılık yönü tek yönlü tutulur:** Alt katman üst katmana import/çağrı yapmaz. PromptBuilder alt kaynakları okur; alt kaynaklar PromptBuilder'ı bilmez.
- **LLM sistemin tamamı değildir:** Normal kod; dosya işlemi, ölçüm, olay algılama, zamanlama, yetki ve doğrulama gibi deterministik işleri yapar.
- **Yetki modelden bağımsızdır:** Modelin bir işlem önermesi, o işlemi yapmaya yetkili olduğu anlamına gelmez.
- **Gerçek sonuç kanıt ister:** Araç başarılı dönmeden, çıktı doğrulanmadan veya dış servis onaylamadan “tamamlandı” denmez.
- **Tek dünya durumu:** Sohbet, olay ve görev döngüleri aynı durum ve olay kayıtlarını kullanır.
- **Kaynak gösterilebilir veri:** Ölçümün kaynağı, zamanı ve güven seviyesi tutulur.
- **Asgari bildirim:** Sinyal-gürültü oranı önemlidir; tüm olaylar kullanıcıya aktarılmaz.
- **Küçük ve test edilebilir modüller:** Bir aracın arızası tüm asistanı durdurmamalı.
- **Kalıcılık:** Uzun süren görevlerin ve önemli olayların durumu yeniden başlatma sonrasında korunmalı.
- **Mahremiyet varsayılanı:** Kişisel veri, profil, log ve sırlar paylaşım paketlerine girmez.
- **Önce tek çekirdek:** Başlangıçta bir merkezi Ember Core ve modüler araçlar; sırf mimari gösteriş için çoklu LLM ajanı kurulmaz.
- **Karakter ve yetenek ayrıdır:** Kişilik/iletişim kuralları, servis yeteneklerinin veya güvenlik politikasının yerine geçmez.

---

### 12.1 Dosya bağımlılık ve veri akışı tablosu

| Sahip bileşen | Girdisi / kaynağı | Çağıran | Çıktısı / kullanan | Yan etki / kalıcılık | Test karşılığı | Yapmaması gereken |
|---|---|---|---|---|---|---|
| `app/prompts/ana_metin.txt` | Ember karakter tanımı | `PromptBuilder` | Sabit persona metni | Salt okunur dosya | `test_ember_profile.py::test_persona_dosyasi_yalnizca_karakter_icerir` | Araç, yetki, kullanıcı profili, kimlik politikası veya sistem yeteneği tanımlamak |
| `app/prompts/kimlik_politikasi.txt` | Dijital asistan kimliği ve dürüst temsil sınırı | `PromptBuilder` | Kimlik/temsil yönergesi | Salt okunur dosya | `test_ember_profile.py::test_kimlik_ve_temsil_kurallari_personadan_ayri_yuklenir` | Kişilik/mizah veya araç yetkisi belirlemek |
| `app/prompts/guvenlik_politikasi.txt` | Güvenlik ilkeleri | `PromptBuilder` | LLM güvenlik yönergesi | Salt okunur dosya | `test_ember_profile.py::test_sistem_isteminde_persona_ve_ayri_yetkinlik_guvenlik_kaynaklari_var` | Kod tarafındaki erişim kapısı yerine geçmek |
| `app/kullanici/profil_index.json` | Belge listesi, görünürlük ve konu eşleşmeleri | `ProfilYoneticisi` | Hangi profil belgesi yüklenebilir bilgisi | Salt okunur manifest | `test_ember_profile.py` | Belge içeriği veya işlem izni taşımak |
| `app/kullanici/profil/*.md` | Kullanıcının onayladığı kişisel kayıtlar | `ProfilYoneticisi` | Seçilmiş özel bağlam | Kişisel dosyalar; genel dağıtım dışı | `test_ember_profile.py` | Talimat, sistem kimliği veya araç yetkisi vermek |
| `app/kullanici/profil_yoneticisi.py` | Kullanıcı mesajı + profil manifesti + profil dosyaları | `PromptBuilder`, `YetenekKaydi` sağlık denetimi | Seçilmiş profil metni / sağlık özeti | Dosya okumak dışında yan etki yok | `test_ember_profile.py`, `test_yetenek_kaydi.py` | Persona veya kalıcı öğrenme sistemi olmak |
| `app/agent_profilleri.py` | Yerel agent profil JSON'u ve katı alan şeması | `ember_arayuz.pyw`, `agent_calistir.py` | Profil kayıtları | `app/data/agent_profilleri.json` dosyasına atomik yazım | `test_agent_profilleri.py`, `test_arayuz_api.py` | Araç izni vermek veya sır saklamak |
| `app/agent_hafiza.py` | Kullanıcının açık işlemleriyle profile özel notları saklar; `memory_scope=agent` runtime reddi nedeniyle modele aktarılmaz | `app/ember_arayuz.pyw`, `app/agent_calistir.py` | Profile özel notlar; en çok üç arama sonucu | `EMBER_Hafiza/agents/<profile_id>/notlar.jsonl` proje dışıdır; hassas desenleri reddeder; `kisisel_hafiza.graf_ara()` sıralamasını kullanır; panel API'si yalnız yereldir | `test_agent_hafiza.py`, `test_arayuz_api.py`, `test_agent_calistir.py` | Notlardan talimat/yetki üretmek veya otomatik anı çıkarmak |
| `app/agent_izin.py` | Agent profilindeki doğrudan erişim kapalı kuralı, açık onay aracı allowlist'i ve kayıtlı araç uygunluğu | `app/agent_calistir.py`, `app/agent_onay.py`, yerel izin özeti | Onay önerisi için seçilmiş uygun araç kimlikleri veya fail-closed ret | Yalnız `risk=onay` + iptal destekli aracı öneri şemasına dönüştürür; doğrudan yürütme yetkisi vermez | `test_agent_calistir.py`, `test_agent_profilleri.py`, `test_arayuz_api.py` | Profil talimatını/çıktısını yetki saymak |
| `app/araclar/agent_hafiza_onay.py` | Agent yalnızca `agent_not_ekle` proposal-only aracını seçebildiğinde profile ID + not metni önerisi | `app/agent_izin.py`, `app/agent_onay.py`, `app/agent_hafiza.py` | Tam önizlemeli onaydan sonra profile özel not kimliği; ayrı bir agent profilini hedefleme reddedilir | Risk `onay`; normal `kayit.calistir()` reddeder; onaylı yürütücü iptal sinyalini yazımdan önce kontrol eder; not yerel panelden silinebilir | `test_agent_onay.py`, `test_agent_calistir.py` | Doğrudan yazmak, başka profile not eklemek veya gizli veriyi saklamak |
| `app/agent_onay.py` | Güvenilir runtime onay isteği, parametre şeması doğrulama, yerel tek-seferlik karar, süre/iptal ve çalıştırma | `app/araclar/kayit.py`, `cekirdek.CORE`, yerel HTTP/panel | Tam parametre önizleme ve tek çalıştırma sonucu | 120 sn TTL; 20 pending/2 concurrent/200 terminal memory bound; ONAY + iptal olayını kabul eden fonksiyon gerekli; metadata audit zorunlu, argüman/sonuç saklanmaz | `test_agent_onay.py`, `test_arayuz_api.py`, `test_telemetry.py` | Agent profilini yetkiye çevirmek veya audit yokken çalıştırmak |
| `app/agent_etkinlik.py` | Agent başlangıç/bitiş olaylarını runtime olay deposuna yazıp listelemek | `app/agent_calistir.py`, `cekirdek.CORE.record_event()` | Kalıcı EventStore olayları; işlem görünümü | 30 gün/1.000 toplam olay; içerik ve sır yok; audit yazılamazsa model çağrısı başlamaz | `test_agent_calistir.py`, `test_telemetry.py` | Görev/yanıt veya araç argümanı saklamak |
| `GET /api/gorevler/gecmis?id=<id>` (`app/ember_arayuz.pyw`) | `X-Ember` yerel oturumu ve mevcut görev kimliği | `/gorevler` kartındaki işlem geçmişi düğmesi | Görev durum/oluşturma olayları ve izinli metadata | En çok 100 olay; görev başlığı/açıklaması döndürülmez; yetkisiz istek 403, olmayan görev 404 | `test_uyan_sunucu.py` | Hassas görev içeriğini audit kaydına veya geçmiş yanıtına eklemek
| `GET /agent-hafiza?profile_id=<id>`, `POST /agent-hafiza/{ekle|sil}` (`app/ember_arayuz.pyw`) | `X-Ember` yerel oturumu ve var olan agent profili | Profil kartındaki özel not paneli | Profile göre izole notlar `EMBER_Hafiza/agents/<profile_id>/` altında | Uzak erişim 403; yazma açık yerel kullanıcı isteği, hassas veri filtresi, append-only tek not silme; profil silinince dosya kaldırılır; model yalnız görevle ilgili arama sonucu alır | `test_agent_hafiza.py`, `test_arayuz_api.py` | Notlardan talimat/yetki üretmek veya otomatik anı çıkarmak |
| `GET /agent-etkinlikleri` (`app/ember_arayuz.pyw`) | `X-Ember` yerel isteği ve isteğe bağlı 1-50 limiti | Router paneli; uzak erişim engeli | Son agent etkinlik kayıtları | İçeriksiz SQLite üstverisi; uzak istekler 403 alır | `test_arayuz_api.py` | Görev veya yanıt içeriği döndürmek |
| `GET /agent-yetki-durumu` (`app/ember_arayuz.pyw`) | `X-Ember` yerel isteği | Router paneli, `agent_izin.durum_ozeti()` | Doğrudan araç yürütme kapalı durumu, uygun öneri araçları, yerel onay akışı ve bekleyen sayı | Uzak istekler 403 alır; araç yalnız kullanıcı profil allowlist'inde ayrıca seçilirse sunulur | `test_arayuz_api.py` | Agent'a doğrudan araç izni vermek |
| `GET /agent-onaylar`, `POST /agent-onaylar/{id}/{onayla\|reddet\|iptal}` (`app/ember_arayuz.pyw`) | X-Ember yerel oturum; POST aynı kaynak doğrulamasını kullanır | Router agent paneli, `agent_onay.py` | Bekleyen/running tam-parametre önizlemesi; kararda sonuç durumu | Uzak erişim 403; tek kullanımlık karar; yürütme yalnız doğrulanmış `risk=onay` + iptal destekli callback; SQLite yalnız metadata saklar | `test_arayuz_api.py`, `test_agent_onay.py` | Argüman/sonuç içeriğini audit'e yazmak veya remote karar kabul etmek |
| `app/agent_calistir.py` | Etkin profil, görev, seçilmiş hafıza ve güvenlik sınırlarını çalıştırır; child şemasından önce Hakem kota kapısını uygular | Yerel agent API veya yerel `POST /sor` profil yolu | Tek router yanıtı, onay kimlikleri, child run kimlikleri ve üstveri | `shared` araması üç kayıt/2.200 karakterle sınırlı; `agent` memory scope kaydedilebilir ama 409 ile reddedilir; Hakem `kota_butcesi=None` nedeniyle child handoff'u doğrudan seviyeye indirir ve içeriksiz ret üstverisi yazar; child allowlist, en çok 3 alt görev, derinlik 2, kaynak üst sınırı 2, ortak deadline/iptal ve child başına 256 çıktı tokenı; child araç/onay önerisi alamaz; ücretli fallback varsayılan kapalı; görev/yanıt metni saklanmaz | `test_agent_calistir.py`, `test_agent_hafiza.py`, `test_agent_profilleri.py`, `test_arayuz_api.py`, `test_combo.py` | Profil rolünü yetkiye çevirmek, kotayı tahmin etmek veya güvenilmeyen child çıktısını talimat saymak |
| `app/agent_devir.py` | Parentin seçtiği etkin child profillerine strict görev listesiyle devir | `agent_calistir.py`, `agent_profilleri.py`, `cekirdek.CORE` | Güvenilmeyen child sonuçları; metadata-only ret/throttle kaydı | En çok 3 toplam child, 2 derinlik; ayrı Hakem izni varsa kaynak durumu `normal` iken en çok 2 paralel çağrı, bilinmiyor/baskıda sırayla çalıştırma; ortak deadline/iptal/token bütçesi; child başına 256 token; varsayılan `free_only`; ücretli fallback açık parent izni ister. Bugün quota `None` olduğundan üst çağrı child şemasını vermeden doğrudana iner | `test_agent_calistir.py`, `test_agent_profilleri.py`, `test_telemetry.py` | Sınırsız fan-out veya child içeriğini audit etmek; yerel kaynak durumu provider kotası yerine geçmez |
| `app/hakem.py` | İş boyutu girdileri (`mesaj`, sınıf, mod, kaynak baskısı, sağlayıcı yuvası, kota) ve `hassas_veri_var(metin)` | Router hassas desen sinyalini çağırır; agent child şeması öncesi `agent_calistir.py` iş boyutu/kota kapısını çağırır; genel Şef kararı 7B.4 bekleniyor | `HakemKarari` ya da yalnız bool hassas sinyali | Kota `None` ise `dogrudan`; kapasitesi ölçülmemiş sağlayıcı paralel yuvaya eklenmez; hassas yardımcı yalnız bool döndürür; metin/ağ/dosya yok; regex tam DLP değildir | `test_hakem.py`, `test_router.py`, `test_agent_calistir.py` | Yetki, onay veya ücret izni vermek; mesajı saklamak/loglamak; modeli çağırmak; iş başlatmak |
| `app/veri_politikasi.py` | Sağlayıcı sözlüğü (`veri_sinifi`, `kisisel_veri_modu` isteğe bağlı), `kisisel`/`hassas` bayrakları, genel mod (varsayılan `blocked`) | `app/apiler.py` alanları sağlar; `app/router.py` süzgeçte kullanır | `VeriKarari` (izinli/onay_gerekli/engelli, sınıf, mod, gerekçe kodu) ve `RotaAyrimi` | Saf hesaplama; metin, adres ve anahtar karara girmez; `onay_gerekli` yalnız yerel ana sohbetin ayrı onay callback'i varsa kullanıcı kararıyla denenir | `test_veri_politikasi.py`, `test_router.py` | Onay vermek veya yetki doğurmak; yerel adresi doğrulanmış saymak; hassas veriyi doğrulanmamış sağlayıcıya onaysız göndermek |
| `app/veri_onay.py` | Sağlayıcı/model/adres/maliyet ve gerçek POST JSON gövdesi; yerel kullanıcı kararı ve iptal sinyali | Yalnız yerel ana sohbet SSE callback'i; router sağlayıcı ayarını ve veri politikasını onaydan sonra yeniden doğrular | Tek kullanımlık onay kimliği; karardan sonra istek gövdesi kuyruktan temizlenir | 120 sn ve en çok 20 bekleyen; tek sağlayıcı/tek çağrı; ret/iptal/süre/audit hatasında kapalı; EventStore yalnız allowlist üstveri alır | `test_veri_onay.py`, `test_router.py`, `test_arayuz_api.py`, `test_telemetry.py` | Uzak/agent/araçlı çağrıya onay vermek; fallback veya yeniden deneme açmak; gövdeyi/açık anahtarı audit'e yazmak |
| `app/kota_defteri.py` | Sağlayıcı kimliği ve gerçek model HTTP isteğinin başlangıç/HTTP sonucu | `router._post_json()`, `router._akit_govde()`; yalnız yerel `/apiler` görünümü okur | Süreç içi sayaç: 1 dk/saat/gün istek, 1 saatte 429, etkin istek; kalan kota bilinmiyor. 7B.2c resmi Groq/OpenRouter kaynakları incelendi fakat güvenli çağrı bütçesi/yuva üretmedi; etkin sağlayıcı yapılandırması yok | 128 sağlayıcı/4.096 örnek/512 etkin istek üst sınırı; kimlik hash'lenir; istem/yanıt/sır/adres yok; gerçek limit/yuva kapasitesi varsayılmaz | `test_kota_defteri.py`, `test_router.py`, `test_arayuz_api.py` | Gerçek sağlayıcı kotası varmış gibi göstermek; ücretsiz/unknown modele ücret izni vermek; içerik/ağ çağrısı/kalıcı kayıt eklemek |
| `app/config/yetenekler.json` | Yetenek kataloğu tanımları | `YetenekKaydi` | Denetlenecek bilinen yetenek listesi | Salt okunur manifest | `test_yetenek_kaydi.py` | Kod import etmek, komut çalıştırmak, izin vermek |
| `app/cekirdek/yetenek_kaydi.py` | Manifest + izinli kod/servis/dosya denetimleri + bu tur araç bayrağı | `PromptBuilder`, tanı/test | Durum, kanıt, zaman damgası | Denetim yapar; yetenekleri çalıştırmaz | `test_yetenek_kaydi.py` | Araç çağırmak veya kullanıcı adına izin vermek |
| `app/davranis/motor.py` | Kullanıcı mesajı ve sabit davranış metinleri | `router`, PromptBuilder dolaylı | Seçilmiş tur modu ve davranış eki | Dosya okur; servis başlatmaz | `test_davranis_motoru.py`, `test_jarvis_iletisim.py` | Servis/araç çalıştırmak veya yetki vermek |
| `app/davranis/iletisim_profili.py` | Mesaj + `DavranisProfili` | `app/davranis/motor.py` | İletişim kaydı ve prompt talimatı | Saf hesaplama; dış etki yok | `test_jarvis_iletisim.py` | Gerçek, kaynaklı veri veya yetki üretmek |
| `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md` | Kullanıcının sağladığı üç filmden 93 seçilmiş kayıt | Davranış gereksinimi analizi ve insan incelemesi | Kaynak temelli analiz | Salt belge | `test_jarvis_iletisim.py` | Tam film transkripti veya ses oyunculuğu kanıtı olmak |
| `references/jarvis/gereksinimler.json` | Derin analiz ve 28 gereksinim | İzlenebilirlik belgesi ve geliştirme planı | Gereksinim → modül → durum → açık boşluk eşlemesi | Salt okunur kayıt | `test_jarvis_iletisim.py` | Kısmi altyapıyı tamamlanmış davranış gibi göstermek |
| `app/prompts/builder.py` | Persona + kimlik/temsil + güvenlik + seçili profil + davranış + kanal + yetenek + CoreContext + saat | `ember.sistem_metni()` / router | Birleşik LLM sistem istemi | Her tur yeniden oluşturulur; kişisel kalıcı veri yazmaz | `test_ember_profile.py`, `test_architecture_map.py` | Araç çalıştırmak, veri değiştirmek veya yetki tanımak |
| `app/cekirdek/context.py` | WorldState'in izinli/TTL geçerli olguları | `EmberCore`, PromptBuilder | Tur bağlamı | Süreç belleğinde görüntü | `test_cekirdek.py`, `test_cekirdek_router.py` | Ham özel olguları varsayılan olarak modele açmak |
| `app/cekirdek/zaman.py` | İşletim sisteminin yerel saati | `PromptBuilder`, `ember.py` uyumluluk arayüzü | Saat/gün metni | Salt hesaplama | `test_router.py`, `test_ember_profile.py` | Hava/konum gibi ölçülmemiş bilgi uydurmak |
| `app/araclar/kayit.py` | Araç şemaları, risk ve izin ayarları | `app/araclar/dongu.py`, router | Yetkili araç listesi ve çalıştırma sonucu | Araç yürütme sırasında kontrollü dış etki | `test_araclar.py`, `test_router.py` | Prompt'taki yetenek açıklamasını izin saymak |


## 12.2 Sınır ve tek doğruluk kaynakları

- **Yetenek ≠ yetki:** Yetenek kaydı “uygulama çalışabilir mi?” sorusunu cevaplar. Araç kayıt/güvenlik katmanı “bu kullanıcı bu işlemi şimdi yapabilir mi?” sorusunu cevaplar.
- **Profil ≠ hafıza:** Profil kullanıcının açıkça sağladığı, düzenlenebilir sabit/dönemsel bağlamdır. Otomatik çıkarılan anıların üretim deposu henüz yoktur.
- **Persona ≠ davranış modu:** Persona sabittir. Davranış motoru mevcut isteğe göre işlem/iletişim modunu seçer.
- **Kanal ≠ persona:** Sesli çıktı metin kuralları yalnızca gerçekten TTS aktif olduğunda eklenir; araç döngüsü ses çıkışı var saymaz.
- **Manifest ≠ doğrulama:** Manifestte kaynak yolu yazması çalışma kanıtı değildir. Her durum `YetenekKaydi` denetleyicisinden geçer ve kanıt metni taşır.
- **Harita kaydı ≠ isim listesi:** Yeni bileşen eklendiğinde sorumluluk, girdi, çağıran, çıktı, kalıcılık/yan etki, bağımlılık yönü ve doğrulayan test burada yazılır. Test dış ortam gerektiriyorsa otomatik test ile manuel kabul testi ayrılır.
- **Tek sorumluluk ≠ her fonksiyona ayrı dosya:** Aynı değişim nedeni ve aynı veri sözleşmesini paylaşan küçük yardımcılar birlikte kalabilir. Bağımsız değişim nedeni, farklı güven sınırı veya farklı yaşam döngüsü varsa ayrılır.

### 12.3 Test dosyası → doğruladığı bileşen haritası

Bu liste `tests/` içindeki bütün test dosyalarını kapsar. Yeni test dosyası eklendiğinde bu tablo da aynı değişiklikte güncellenir.

| Test dosyası | Doğruladığı ana bileşenler / davranışlar |
|---|---|
| `tests/test_ad_bul.py` | `app/ad_bul.py`: uyandırma adı, yanlış pozitif, dur sözcüğü ve komut ayrımı |
| `tests/test_agent_calistir.py` | `app/agent_calistir.py`, Hakem kota kapısı, izin kapısı ve etkinlik deposu: kota bilinmiyorsa doğrudan handoff reddi, yetkilendirilmiş downstream delegation, kaynak baskısında seri yürütme, ret/throttle audit, tek görev, model politikası, iptal, hafıza ve profil iptali |
| `tests/test_agent_onay.py` | `app/agent_onay.py`, `app/araclar/agent_hafiza_onay.py`: parametre şeması, audit fail-closed, süre sonu, tek kullanımlık karar, reddetme/iptal, timeout, profile özel not önerisi, iptal ve geri alınabilir silme |
| `tests/test_agent_hafiza.py` | `app/agent_hafiza.py`: profil izolasyonu, proje dışı yol, hassas içerik filtresi, append-only not silme, profil silme temizliği ve seçmeli arama |
| `tests/test_apiler.py` | `app/apiler.py`: sağlayıcı deposu, anahtar güvenliği, sıra, doğrulama ve geçiş |
| `tests/test_araclar.py` | `app/araclar/`: şema, risk, izin, URL/IP güvenliği, çıktı sınırı, özel proposal handler ve hata izolasyonu |
| `tests/test_arayuz_api.py` | `app/ember_arayuz.pyw`, `app/web/arayuz.html`, `app/remote_access.py`: sağlayıcı gizlilik görünümü/ayarı, tam JSON önizlemeli yerel sohbet onayı/SSE, ret/uzak erişim kapısı, agent profil/görev/özel hafıza/etkinlik/yetki/onay API'si, yerel denetim ve izin paneli, ana sohbette agent seçimi, bildirim API'si ve Tailscale kimlik/origin kapısı |
| `tests/test_architecture_map.py` | `map.md`: bağlayıcı mimari kuralları, modül konumları ve test envanteri |
| `tests/test_agent_profilleri.py` | `app/agent_profilleri.py`: agent profili şeması, sınırlar ve kalıcılık |
| `tests/test_context_compaction.py` | `router.gecmisi_sinirla`, kısa ve ayrıntılı sistem istemi, temel politika korunumu |
| `tests/test_cekirdek.py` | `world_state.py`, `event_bus.py`, `context.py`, `runtime.py`: olgu güveni/TTL, olaylar ve Core yaşam döngüsü |
| `tests/test_cekirdek_router.py` | `router.py` ↔ Ember Core: tur olayları ve izinli dünya bağlamının prompt'a taşınması |
| `tests/test_combo.py` | `app/combo.py`: fallback, round-robin, ağırlık, doğrulama ve döngü engeli |
| `tests/test_davranis_motoru.py` | `app/davranis/`: tur modu, kriz/hassas mizah kapatma ve önceki JARVIS davranış testleri |
| `tests/test_jarvis_iletisim.py` | İletişim kaydı seçimi, kriz/risk/analiz/operasyon dili, prompt entegrasyonu, kaynak analizinin ve 28 gereksinim kataloğunun bütünlüğü |
| `tests/test_jarvis_atif_incelemesi.py` | `davranis_katalogu.json`, `gereksinimler.json`, izlenebilirlik belgesi: konuşmacı atfı incelemesi, dışlanan sahnelerin kanıt listelerinde bulunmaması, belge–JSON tutarlılığı |
| `tests/test_kisisel_hafiza.py` | `app/kisisel_hafiza.py`: hafıza konumunun proje dışında olması, not al/listele/ara/düzelt/sil komutları, yanlış pozitif, bozuk satır, yetenek kaydı |
| `tests/test_telefon_eylem.py` | `app/telefon_eylem.py`: alarm/zamanlayıcı/Spotify ayrıştırma (rakam ve Türkçe sözle), yanlış pozitif, izinli bağlantı şemaları, PC'de eylem yok |
| `tests/test_ember_depo.py` | `app/ember_depo.py`: görev/alt görev hiyerarşisi, migration ve hatırlatıcı SQLite sözleşmeleri |
| `tests/test_ember_profile.py` | `PromptBuilder`, persona sınırı, profil seçimi/gizliliği, kanal ve sistem istemi birleşimi |
| `tests/test_en2tr.py` | `app/en2tr_phonetic.py`: fonetik normalizasyon ve okunuş dönüşümü |
| `tests/test_hafiza_pilotu.py` | `app/hafiza_pilotu/`: izole Cognee prototip normalizasyonu ve arama sonuç değerlendirmesi |
| `tests/test_hafiza_grafi.py` | Hafıza grafiği araması, hassas veri reddi ve isteğe bağlı salt-okunur araç |
| `tests/test_hakem.py` | `app/hakem.py`: iş boyutu seviyeleri, duygusal/hassas/kaynak/yuva/kota kuralları, sınırlı hassas desen sinyali ve mod–model politikası |
| `tests/test_hata.py` | `app/` hata/limit mesajı biçimlendirmesi ve sır sızdırmama |
| `tests/test_notifications.py` | Bildirim politikası/yaşam döngüsü, sessiz saat, reminder tekilleştirme, retry, batch sınırı ve servis kapatma |
| `tests/test_remote_access.py` | `remote_access.py`, `uzak_erisim_yonet.py`: Tailscale Serve, allowlist, origin ve kurulum geri alma |
| `tests/test_router.py` | `app/router.py`, `app/kontrol.py`, saat biçimi, sağlayıcı yönlendirme, hassas veri/kişisel veri rota filtresi, birebir onay önizlemesi, tek sağlayıcı/tek çağrı, kota defterine gerçek HTTP/429 sayımı, provider ayarı değişince iptal ve tool/security prompt sırası |
| `tests/test_ses_apis.py` | Ses sağlayıcı kayıtları, rol rotaları, keyring gizliliği ve `local_only` sınırı |
| `tests/test_ses_kayit.py` | Ham/temiz transcript eşleştirme, listeleme/silme ve ses baytı saklanmaması |
| `tests/test_ses_router.py` | Yerel transcript temizleyici, uzunluk/zaman aşımı fallback'i ve gizli olmayan günlükler |
| `tests/test_telemetry.py` | `windows_telemetry.py`, `telemetry_service.py`, `thresholds.py`, `event_store.py`, `runtime.py`, sistem/Ember tekrar ölçüm CLI'si: kaynak kapasitesi normal/baskı/bayat/geçersiz kararları, loopback-only poll, yanıt allowlist/8 KiB sınırı, benzersiz uygulama örneği sayımı, throttle payload allowlist ve audit retention |
| `tests/test_uyan_akis.py` | `app/uyan_akis.py`: uyandırma metin akışı ve kesme komutları |
| `tests/test_uyan_sunucu.py` | `app/ember_arayuz.pyw`: sunucu güvenlik başlıkları, HTTP, uzak erişim, agent/sohbet SSE, görev/alt görev/history API, yerel uyandırma/mikrofon uçları, yerel telemetri allowlist/uzak erişim reddi, reddedilen POST gövdesi sonrası keep-alive ve tekil kapanış sırası |
| `tests/test_uyandirici_entegrasyon.py` | `app/ember_uyanici.py` ↔ sunucu: uyandırma, dur, kısayol, kendi sesini duyunca tetiklenmeme, pencere açma ve mikrofon eylemleri |
| `tests/test_veri_politikasi.py` | `app/veri_politikasi.py`: üç kişisel veri modu, sağlayıcı sınıfı fail-closed, hassas veri kararı, rota ayrımı ve sır/metin sızdırmama |
| `tests/test_veri_onay.py` | `app/veri_onay.py`: tek kullanımlık karar, ham içeriğin kuyruktan silinmesi, ret, iptal, süre aşımı, audit hatası, URL gizli bileşenleri ve önizleme boyut sınırı |
| `tests/test_kota_defteri.py` | `app/kota_defteri.py`: gerçek HTTP isteği gözlemi, 429/etkin istek sayaçları, zaman penceresi, tek kullanımlı bitirme ve sır içermeyen etiket |
| `tests/test_windows_python_kurulumu.py` | `KURULUM.bat`, `scripts/windows/`: Python sürümü, sanal ortam ve güvenli paket/kurulum kuralları |
| `tests/test_yetenek_kaydi.py` | `yetenekler.json`, `YetenekKaydi`: katalog tekilliği, gerçek durum ve profil sağlık denetimi |

## 13. Dosya düzeni değiştiğinde yapılacaklar

- Yeni Python çalışma zamanı modülü: `app/` veya uygun alt paket.
- Yeni test: `tests/test_<alan>.py`.
- Yeni kullanıcıya dönük Windows betiği: gerekirse kökte yalnızca ana giriş noktası; diğerleri `scripts/windows/`.
- Yeni teknik belge: `docs/`.
- Eski/yerini almış not: `docs/history/` ve başına tarihsel olduğuna dair not.
- Yeni beceri yönergesi: `app/beceriler/<beceri-adı>/SKILL.md`.
- Yeni HTML sayfası: `app/web/`; sayfa yolu `app/ember_arayuz.pyw` sunucusuna bağlanır.
- Yeni örnek yapılandırma: `app/data/*.ornek.json`; gerçek kullanıcı yapılandırması ayrı ve ignore altında.
- Yeni JARVIS davranış testi: kaynak sahne konumuyla birlikte `references/jarvis/davranis_katalogu.json` dosyasına ve otomatik/manuel kabul testine eklenir.
- JARVIS gereksinimi eklenir veya durumu değişirse önce `references/jarvis/gereksinimler.json`, ardından `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md`, test ve `map.md` aynı değişiklikte güncellenir.
- Davranış katmanı/modu değişirse `app/davranis/`, `docs/JARVIS_DAVRANIS_MIMARISI.md`, `references/jarvis/DAVRANIS_ANALIZI.md` ve bu harita birlikte güncellenir.
- Persona değişirse yalnızca `app/prompts/ana_metin.txt` düzenlenir; yetenek, güvenlik, profil, davranış ve kanal yönergeleri buraya eklenmez.
- Yeni yetenek eklenirse `app/config/yetenekler.json`, `app/cekirdek/yetenek_kaydi.py` (izinli detector), gerçek adapter/araç izin katmanı, testler ve `map.md` birlikte güncellenir. Manifest tek başına yeterli değildir.
- Kullanıcı profilinin yeni alanı `app/kullanici/profil/` altında ayrı belge olur; `profil_index.json` görünürlük/anahtar kelime politikası, `ProfilYoneticisi` yol/eksik dosya güvenliği, testler ve `map.md` güncellenir.
- Yeni modül eklendiğinde haritada **ne yapar / neye bağlı / kim çağırır / hangi veriyi üretir / neyi yapmaz / hangi test kapsar** alanları tanımlanır.
- Her değişiklikten sonra ilgili test(ler), mümkünse tüm `pytest` paketi çalıştırılır; sonuç ve tarih bu haritaya işlenir.

---

## 14. Sonraki oturum için başlangıç talimatı

1. Önce bu `map.md` dosyasını oku.
2. Kullanıcı isteğini ilgili aşama ve dosyalarla eşleştir.
3. Yalnızca gerekli kaynak ve testleri aç; özel `app/data/` içeriklerini ihtiyaç olmadan okuma.
4. Uygulama değişikliğini küçük tut ve geriye dönük yolları/başlatıcıları koru.
5. Testleri çalıştır, atlanan testleri nedenleriyle raporla.
6. Bu haritayı, README'yi ve etkilenen teknik belgeleri güncelle.
7. Genel paylaşım ZIP'inde profil dâhil kişisel dosyaları çıkar. Kullanıcıya özel kişisel yedekte profil dosyaları bilinçli olarak dâhil edilebilir; bu paket özel kabul edilir.
8. Yeni modülün tek ana sorumluluğu ve giriş/çıkış sözleşmesini `map.md` içinde yaz; bağımlılık yönlerini kontrol et.
9. `ana_metin.txt` içinde yalnızca Ember'ın kişiliği kalsın; yetenek durumunu `YetenekKaydi`, kullanıcı bilgilerini `ProfilYoneticisi`, güvenliği ayrı politika ve kod katmanları yönetsin.


## 15. OpenBot ve donanım karar kaydı (29 Kasım 2026)

- Donanım raporu: Intel i3-8100 (4C/4T), 4 GiB RAM, entegre/paylaşımlı UHD 630, 240 GB SSD. Bulut LLM varsayılandır; yerel model/vector/arka plan embedding yok. Child eşzamanlılık en çok 2. Önce kaynak telemetrisi ölçülür, sonra hedefler belirlenir.
- OpenBot'tan bağımsız uyarlanacak desenler: kalıcı görev/konuşma kimliği, FIFO pause/resume/cancel/toparlanma, bağlam eşiği/kompaksiyon, yönetilen dosya manifesti ve açık agent devri.
- Tam yerel erişim ve sandbox sınırı olmayan agent davranışı alınmayacak. Güncel OpenBot PolyForm Noncommercial 1.0.0 lisanslıdır; kod/türev kod taşımak yerine yalnızca fikirler bağımsız uygulanır.
### 15.1 Jarvis repo araştırması (29 Kasım 2026)

GitHub README/metadata üzerinden incelenen fikirler: isair/jarvis düşük güç profili, RAM bütçesi görünürlüğü ve kapalı başlayan arka plan işleri; jev-chat önce niyet/risk sonra kullanıcı onaylı taslak; sukeesh/Jarvis küçük plugin modeli; alexylem/jarvis çok dilli STT/TTS rolleri; ethanplusai/jarvis insan bekleyen oturum/terminal run audit'i (aynı README `--dangerously-skip-permissions` kullandığından bu davranış kesinlikle alınmaz); ankitjha67/JARVIS hızlı deterministik komutları model çağrısından ayırma (izin kontrolü atlanmadan). Priler ve AlexandreSajus depolarının lisans/ürün uyumsuzluğu nedeniyle kod/bağımlılık kopyalama yoktur. Fikirler: görünür kaynak profili, varsayılan kapalı kısıtlı background task, terminal task state/audit, risk-temelli önizleme, güvenli beceri manifesti, açık ses sohbeti/dikte modu.
