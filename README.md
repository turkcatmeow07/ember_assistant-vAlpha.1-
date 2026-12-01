# EMBER

Windows üzerinde çalışan, Python tabanlı kişisel asistan prototipi.

Bu depo; uygulama kaynaklarını, testleri, belgeleri, referansları ve Windows yardımcı betiklerini birbirinden ayırır. Yeni geliştirme oturumunda önce `map.md` okunur; ardından yalnızca ilgili kaynaklar ve testler açılır.

## Klasör yapısı

```text
EMBER/
├── app/                    # Uygulamanın Python kaynakları ve çalışma verileri
│   ├── araclar/            # Web, beceri ve MCP araç katmanı
│   ├── beceriler/          # Asistanın okuyabildiği görev yönergeleri
│   ├── davranis/           # Çok katmanlı davranış motoru, sabit katmanlar ve tur modları
│   ├── cekirdek/           # WorldState, EventBus, telemetri, bildirim merkezi ve EmberCore
│   ├── data/               # Varsayılan şablonlar ve dil kaynakları
│   ├── diagnostics/        # Eski/isteğe bağlı tanı araçları
│   ├── hafiza_pilot/       # İzole Cognee hafıza denemesi (üretim hafızası değil)
│   ├── kullanici/          # Özel profil belgeleri, manifest ve profil yöneticisi
│   ├── config/             # Yeteneğin katalog tanımları
│   ├── prompts/            # Yalnızca persona, güvenlik/kanal politikaları ve PromptBuilder
│   └── web/                # arayüz, panel ve görev sayfaları
├── docs/                   # Teknik belgeler ve geçmiş notları
├── references/jarvis/      # Davranış analizi için kaynak metinler
├── scripts/windows/        # İkincil Windows bakım/kurulum betikleri
├── tests/                  # Pytest testleri
├── EMBER.bat               # Günlük başlatıcı
├── KURULUM.bat             # İlk kurulum
├── KUR.bat                 # İsteğe bağlı TTS bağımlılık kurulumu
├── requirements*.txt       # Bağımlılık listeleri
├── pytest.ini
└── map.md                  # Tek giriş noktası: proje haritası ve geliştirme planı
```

Yerel eski verileri yeni konuma taşıma adımları için [`MIGRASYON.md`](MIGRASYON.md) dosyasına bak.

## İlk kurulum ve çalıştırma

1. Windows'ta Python 3.11, 3.12 veya 3.13 kurulu olmalı. Bu sürümde EMA Lightning için Python 3.13 önerilir.
2. `KURULUM.bat` dosyasını çalıştır. Ayrı `.venv` ortamını oluşturur, çekirdek paketleri ve EMA Lightning hoparlör çıkışını kurar.
3. `scripts/windows/GUVENLI_GUNCELLE.bat` dosyasını çalıştırarak Windows Kimlik Bilgisi Kasası desteğini kur.
4. `EMBER.bat` ile uygulamayı başlat. API sağlayıcısını uygulama arayüzünden yapılandır.
5. Hoparlör denemesi için `scripts/windows/SES_TEST.bat` kullan.

## Windows yardımcı betikleri

İkincil betikler `scripts/windows/` altındadır. Bu betikler kendi konumlarından çalıştırılabilir; proje kökünü kendileri bulur.

| Betik | İşlev |
|---|---|
| `scripts/windows/ARAC_KUR.bat` / `scripts/windows/ARAC_DURUM.bat` | Web ve MCP araç katmanını kurar / durumunu gösterir |
| `scripts/windows/HAFIZA_PILOT_KUR.bat` | Ana ortamdan ayrı Cognee pilotunu kurar ve test eder |
| `scripts/windows/GRAPHIFY_KUR.bat` | Geliştirme ortamı için Graphify kurar |
| `scripts/windows/UZAK_ERISIM_KUR.bat` / `scripts/windows/UZAK_ERISIM_DURUM.bat` / `scripts/windows/UZAK_ERISIM_DURDUR.bat` | Tailscale üzerinden özel mobil erişimi yönetir |
| `scripts/windows/MIKROFON_TEST.bat` / `MIKROFON_SIFIRLA.bat` / `UYANICI.bat` / `UYANICI_KUR.bat` / `UYANICI_KALDIR.bat` | Mikrofon aygıt testi; mikrofon ayarlarını sıfırlama; uyandırıcıyı elle başlatma; Windows açılışında otomatik başlatma kısayolu ekleme / kaldırma |
| `scripts/windows/PYTHON_SURUM_KONTROL.bat` | Kurulu Python sürümlerini listeler |
| `scripts/windows/TELEMETRI_TEST.bat` | Windows CPU/RAM/disk/pil API tanısı; dosyaya veya DB'ye yazmaz |

Eski ngrok tünel yardımcıları bu sürümde paketten çıkarıldı; sunucu `X-Forwarded-*` başlıklarıyla gelen eski ngrok isteklerini reddeder. Eski yerel `ngrok_ember.yml` / `ngrok_erisim.txt` dosyalarını taşımayın. Daha önce paylaşılmış olabilecek parola veya authtoken'ı iptal edin/yenileyin. Mobil erişim için yalnızca Tailscale Serve kullanılır. API anahtarları ve kişisel ayarlar kaynak paketine dahil edilmez.

## Mevcut çalışma durumu

- Yazılı sohbet ve yerel HTTP arayüzü bulunur.
- `app/prompts/ana_metin.txt` yalnızca Ember'ın kişiliğini ve karakter sesini taşır. İsim açılımı ve insan/AI temsili gibi kimlik kuralları `app/prompts/kimlik_politikasi.txt` içindedir; görev yürütme, güvenlik, kullanıcı profili, kanal biçimi ve yetenek listesi persona dosyasında bulunmaz.
- Sistem istemini `app/prompts/builder.py` birleştirir. Persona, kimlik/temsil politikası, güvenlik politikası, konuya göre seçilmiş kullanıcı profili, davranış katmanları, gerçek yetenek kaydı, gerçek ses kanalı politikası ve CoreContext ayrı kaynaklardan gelir.
- Çok katmanlı davranış motoru her turda sohbet, durum raporu, analiz, mühendislik, uygulama, sorun giderme, hassas veya kriz modu seçer; seçilen mod mevcut LLM istemine eklenir.
- Kullanıcı profili `app/kullanici/profil/` altında konu bazlı özel dosyalardadır. `profil_index.json` görünürlük politikasını, `profil_yoneticisi.py` güvenli seçimi yönetir. Profil belgeleri bu kişisel pakette bulunur; genel kaynak paylaşımına girmez.
- `app/config/yetenekler.json` yetenek kataloğudur; `app/cekirdek/yetenek_kaydi.py` her tur gerçek durumu kod ve yapılandırmadan denetler. Bu kayıt yetki vermez; araç izinleri kod tarafındadır.
- JARVIS kaynaklarından 93 sahne ve 14 davranış gereksinimi çıkarılmıştır. Replikler kopyalanmaz; davranış ilkeleri `references/jarvis/davranis_katalogu.json` ve `references/jarvis/DAVRANIS_ANALIZI.md` içinde izlenir.
- API sağlayıcıları `app/apiler.py` üzerinden yönetilir; sırlar Windows Kimlik Bilgisi Kasası'nda tutulacak şekilde tasarlanmıştır.
- EMA Lightning hoparlör çıkışı ayrı bir ses modülüdür.
- Ortak not hafızası: `not al: ...`, `notlarım`, `not ara ...`, `son notu sil`. Notlar proje klasörünün dışında (`~/EMBER_Hafiza`, Windows'ta `C:\Users\<ad>\EMBER_Hafiza`) tutulur; EMBER klasörünü silsen de kalır. PC ve telefon aynı notları kullanır.
- "Ember" / "Hey Ember" sesli uyandırma bu bilgisayarda açıktır: yerel, çevrimdışı Vosk modeli yalnızca uyandırma sözünü ve ardından gelen komutu metne çevirir; ham ses kaydedilmez ve buluta gitmez. Komut, yazılmış mesaj gibi işlenir. Yalnızca masaüstü oturumunda çalışır; telefondan açılamaz. Ctrl+Alt+M mikrofonu açıp kapatır. Ayrıntı `docs/MIKROFON_KONTROL.md`. Gerçek Windows mikrofonuyla uçtan uca doğrulanmadı.
- Davranış motoru tur başına yönerge seçer. `app/cekirdek/` altında WorldState, EventBus, CoreContext ve EmberCore bulunur; router tur/sağlayıcı olaylarını yayınlar.
- Windows üzerinde GUI başlangıcında 30 saniyelik salt-okunur telemetri CPU/RAM/sistem diski/pil ölçümlerini toplar; WorldState değerlerine TTL ekler.
- CPU/RAM/disk/pil eşik geçişleri EventBus olayına dönüşür. Seçilmiş alarm/sensör olayları `app/data/ember_core.db` içinde 30 gün ve en fazla 1000 kayıt olarak saklanır; ham konuşma ve sırlar kaydedilmez.
- P2.2 ile CPU/RAM/disk/pil eşikleri uygulama içi bildirim merkezine aktarılır. `/panel#bildirimler` sekmesinden bildirimler okunabilir, kapatılabilir; sessiz saat ve tekrar susturma tercihleri düzenlenebilir. Kritik alarmlar sessiz saatleri aşar. Henüz Windows Action Center toast veya otomatik düzeltici işlem yoktur. Gerçek Win32 donanım testi için `scripts/windows/TELEMETRI_TEST.bat` çalıştırılmalıdır.
- P3.0 ile Tailscale Serve arkasından tek Ember çekirdeğine özel mobil erişim ve ana ekrana eklenebilir PWA eklendi. Ayrıntılar ve sınırlar `docs/MOBIL_ERISIM_KURULUM.md` ile `docs/UZAK_ERISIM_VE_MOBIL_MIMARI.md` içindedir. Kaynak kodu ve HTTP güvenlik kontrolleri testlidir; gerçek Windows/Tailscale/Android/iOS uçtan uca bağlantısı bu ortamda çalıştırılmadı.
- Dünya modeline yazılan olgular varsayılan olarak LLM istemine aktarılmaz. Yalnızca güvenilir, herkese açık ve `prompt_visible=True` olarak açıkça işaretlenmiş kayıtlar aktarılır.
- EventBus son 200 olayı RAM içinde tutar; WorldState süreç belleğindedir ve sensörler periyodik olarak yeniler. Alarm olayları ve kullanıcı bildirimleri `app/data/ember_core.db` içinde ayrı tablolarla tutulur. Genel amaçlı arka plan görev yöneticisi ve merkezi PolicyEngine henüz yoktur.
- Görev ve hatırlatıcı kayıtları `app/ember_depo.py` ile SQLite'ta tutulur. Zamanlanmış bildirim servisi henüz tamamlanmamıştır.
- Web/MCP araç katmanı modülerdir; MCP varsayılan olarak kapalıdır.
- Cognee denemesi ana uygulama hafızasına bağlı değildir.
- Core veri sözleşmeleri, olay adları ve güvenlik sınırları `docs/EMBER_CORE_MIMARISI.md`; sessiz saat, tekrar susturma ve bildirim HTTP API'si `docs/BILDIRIM_POLITIKASI.md` içinde belgelenmiştir.

Bu maddeler mimari özeti niteliğindedir; gerçek Windows telemetri API testi, canlı dış servis, Tailscale/telefon bağlantısı veya ses aygıtı testi yerine geçmez. Davranış sınıflandırması kural tabanlı ilk sürümdür; ek algılayıcılar, görev/hatırlatıcı bildirimleri ve genel olaylardan proaktif görev üretimi henüz tamamlanmamıştır. Core sözleşmeleri ve olay akışı için `docs/EMBER_CORE_MIMARISI.md` dosyasına bak. Ayrıntılı ve dosya bazlı durum `map.md` içindedir.


## Telefonda / uzaktan erişim (P3.0)

EMBER, ayrı bir telefon botu yerine mevcut tek çekirdeğe bağlanan mobil web/PWA istemcisi sunar. İlk özel erişim yöntemi Tailscale Serve'dir; genel internete açık Funnel veya port yönlendirme kullanılmaz.

1. Windows bilgisayara ve telefona Tailscale kurup aynı hesapla oturum aç.
2. Önce `KURULUM.bat` ile Python ortamını hazırla.
3. `scripts/windows/UZAK_ERISIM_KUR.bat` dosyasını çalıştır; Tailscale HTTPS/Serve yapılandırmasını tamamla.
4. Kurulum sonunda yazdırılan `https://...ts.net` adresini telefonda aç ve ana ekrana ekle.
5. Durum ve kapatma için aynı klasördeki `UZAK_ERISIM_DURUM.bat` ve `UZAK_ERISIM_DURDUR.bat` dosyalarını kullan.

Ayrıntılı adımlar: `docs/MOBIL_ERISIM_KURULUM.md`. Mimari ve sınırlar: `docs/UZAK_ERISIM_VE_MOBIL_MIMARI.md`. Gerçek cihaz kabul listesi: `docs/P3_MOBIL_KABUL_TESTI.md`.

**Güvenlik:** Eski ngrok `X-Forwarded-*` yolu sunucu tarafından reddedilir. Tailscale Serve yalnızca tailnet içinde paylaşım yapar; HTTPS sertifika şeffaflık kaydında cihaz adı görünebilir.

**Sınır:** Bu sürümde bilgisayar açık, uyanık, Windows oturumu açık, internet ve Tailscale çalışır durumda olmalıdır. Otomatik başlangıçla Windows oturumu açıldığında Ember arka planda başlar; ekran kilitlenebilir. PWA metin sohbeti, görev, hatırlatıcı ve bildirim desteği sunar; telefon mikrofonu/ses çıkışı, Web Push ve PC yönetim ekranları uzaktan açık değildir. Bilgisayar kapalıyken gerçek 7/24 erişim için ileride sürekli açık bir Ember Core sunucusu gerekir.

## Testler

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

Test ayarları `pytest.ini` içinden `app/` modüllerini ve `tests/` klasörünü kullanır.

Son yerel regresyon (Linux çalışma ortamı, `cmudict` kurulu değil): `424 passed, 20 failed, 0 skipped` (27 Kasım 2026); 20 hatanın tamamı `tests/test_en2tr.py` içindedir ve `cmudict` eksikliğiyle ilişkilidir, Windows kurulumunda yeniden çalıştır. Önceki kayıtlı sonuç: `304 passed, 24 skipped`. Atlanan testler: 23 kapalı mikrofon/uyandırıcı entegrasyonu ve 1 isteğe bağlı MCP bağımlılığı. Gerçek Windows/Tailscale/telefon bağlantısı ayrıca doğrulanmalıdır; ayrıntı `map.md` içindedir. Windows/Tailscale/telefon uçtan uca testi otomatik yerel testlerle karıştırılmaz.

## Gizlilik ve yerel veriler

`app/data/` altında kişisel API ayarları, MCP yapılandırması, önceki sürümden kalmış olabilecek ngrok erişim bilgileri, günlükler ve veritabanları yerel kullanım içindir. Bunlar Git/ZIP/Graphify dışındadır. Kişisel kullanıcı profili `app/kullanici/profil/*.md` altındadır; bu dosyalar `.gitignore` ile genel kaynak paylaşımından çıkarılır. Bu kullanıcıya özel ZIP profil belgelerini kasıtlı olarak içerir; paketi herkese açık depoya yükleme veya başka kişiye gönderme. Genel dağıtım paketinde profil çıkarılmalıdır. `app/prompts/ana_metin.txt` yalnızca Ember'ın kişiliğidir; isim/kimlik ve insan/AI temsili sınırı `app/prompts/kimlik_politikasi.txt` içindedir. Ana sistem istemi `app/prompts/builder.py` tarafından ayrı kaynaklardan birleştirilir. Paket paylaşım sınırı `docs/PAKET_GIZLILIK.md` içinde açıklanır.

## Geliştirme ilkesi

Önce çalışan davranışları koru. Her modülün tek ana sorumluluğu olsun; küçük, sıkı bağlı işlevler sırf dosya sayısı artsın diye parçalanmasın. Persona, yetenek, güvenlik, kullanıcı profili, davranış ve kanal politikaları ayrı kaynaklarda tutulur. Yetenek kataloğu izin vermez; gerçek izin kontrolü kod katmanındadır. Kod, dosya yapısı, veri akışı veya bağımlılık değiştiğinde `map.md` aynı geliştirme içinde dosyanın amacı, girdisi, çıktısı, çağıranı ve bağımlılıklarıyla güncellenir.


## JARVIS davranış hedefi

Ember'ın kişiliği JARVIS referansından esinlenir: sakin, hazırcevap, “efendim” diyen ama susmayan, kuru mizahlı, bildiğiyle bilmediğini ayıran bir çalışma ortağı. Referansın adı istemlerde anılmaz; yalnızca açıklanır (bkz. `docs/KISILIK_REFERANSI.md`). Ember, JARVIS'in repliklerini taklit etmek yerine seçilmiş 93 sahneden çıkarılan davranış gereksinimlerini uygular. Tam analiz `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md`, tekil gereksinimler `references/jarvis/gereksinimler.json`, durum/boşluk eşlemesi `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md` içindedir. Tur iletişim kaydı `app/davranis/iletisim_profili.py` ile seçilir; persona `app/prompts/ana_metin.txt` dosyasında ayrı kalır.
