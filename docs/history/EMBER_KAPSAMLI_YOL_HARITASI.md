# EMBER — Kapsamlı Kişisel Asistan Yol Haritası

**Plan tarihi:** 24 Kasım 2026  
**Proje temeli:** Kullanıcının gönderdiği EMBER ZIP'i; orijinal arşiv değiştirilmedi.  
**Hedef:** İnsan asistanının organizasyon becerileri + modern AI ajanlarının muhakeme/araç kullanımı + J.A.R.V.I.S. tarzı bilgisayar/ortam farkındalığı.  
**Prensip:** Ücretsiz/açık kaynak ve yerel kullanım öncelikli; mevcut çalışan parçaları koru; her şeyi tek seferde kurma.

---

## 1. Yönetici kararı

EMBER'i sıfırdan yazmıyoruz. Mevcut Python/Windows uygulamasını koruyup çevresine küçük, bağımsız yetenekler ekliyoruz. Teknoloji seçiminde “en popüler” olmak tek başına yeterli değil: kurulum kolaylığı, yerel çalışma, maliyet, Türkçe desteği, lisans, bakım yükü ve mevcut koda uyum birlikte değerlendiriliyor.

En önemli düzeltme: **Graphify ve kişisel hafıza aynı şey değil.**

- **Graphify:** EMBER'in kaynak kodunu, modüllerini, fonksiyonlarını, import/çağrı ilişkilerini ve teknik belgelerini sorgulanabilir bir proje grafiğine dönüştürür. Geliştirirken EMBER'in kendi mimarisini anlamak için kullanılacak.
- **Cognee (pilot adayı):** Kullanıcı tercihleri, geçmiş konuşmalardan çıkarılan anılar, kararlar, kişiler, projeler ve olaylar için uzun süreli kişisel/deneyimsel hafıza adayı.
- **SQLite:** Görev, hatırlatıcı, izin, ayar ve yapılan işlemlerin kesin/denetlenebilir kayıt deposu.

Graphify yerel açık kaynak motoru, kullanıcının hayatını hatırlayan kişisel hafıza olarak kullanılmayacak. Graphify Cloud'da repo ile bağlantılı Wiki/Memory özellikleri bulunuyor; bunlar barındırılan ürün ve plan/hesap koşullarına bağlı. Kişisel sohbet hafızası için buna güvenmeyeceğiz.

## 2. Şu anda elimizde ne var?

### Korunacak bileşenler

| Dosya / grup | Bugünkü rol | Karar |
|---|---|---|
| `ember.py` | Ana sohbet döngüsü, sistem talimatı, kısa mesaj geçmişi | Korunacak; hafıza çağrısı daha sonra eklenecek |
| `router.py` | Sohbet/kod/duygusal sınıflandırma, sağlayıcı seçimi, fallback ve akışlı yanıt | Korunacak; ilk aşamada yeni ajan çatısıyla değiştirmeyeceğiz |
| `apiler.py` | Model sağlayıcı ayarları ve API istek kimlik bilgileri | Anahtar depolaması güvenli kasaya taşındı |
| `combo.py` | Sağlayıcı rotaları ve yedekleme stratejileri | Korunacak |
| `kontrol.py` | Yanıt denetimi | Korunacak; güvenlik testleri genişletilecek |
| `ember_arayuz.pyw`, `arayuz.html`, `panel.html` | Windows masaüstü arayüzü ve yönetim paneli | Korunacak; yeni özellikler aynı arayüze eklenecek |
| `ember_uyanici.py`, `uyan_akis.py`, `ad_bul.py`, `vosk_model/` | Vosk tabanlı çevrimdışı uyandırma | Korunacak |
| `ember_sesli.py` | EMA Lightning ses üretimi ve akış | Korunacak; mikrofon/konuşma hattı ayrıca iyileştirilecek |
| `en2tr_phonetic.py`, `ingilizce_norm.py`, `data/*50k.txt` | Türkçe TTS telaffuz dönüşümü | Korunacak |
| `ana_metin.txt`, `profil.txt` | Kişilik talimatı ve kişisel profil | Kişilik korunacak; profil hafızaya taşınırken kullanıcı kontrolü şart |
| `test_*.py` | Birim ve entegrasyon testleri | Korunacak ve aşama aşama genişletilecek |

### Mevcut sınırlamalar

- Sohbet bağlamı kısa tutuluyor; kalıcı kişisel/ilişkisel hafıza yok.
- Takvim, alarm, e-posta, görev ve kişi yönetimi gerçek araçlarla bağlı değil.
- Bilgisayar ve tarayıcı üzerinde güvenli eylem katmanı yok.
- Görsel/ekran anlama, kamera, akıllı ev ve çoklu cihaz yönetimi yok.
- Proaktif günlük brifing ve yaklaşan işleri izleme henüz yok.
- Bağımlılık ve kurulum dokümantasyonu eksikti; başlangıç dosyaları eklendi.
- Önceki paket içinde anahtarlar düz metin dosyada bulunuyordu; bu kopyada sırlar temizlendi ve uygulama kodu Windows Credential Manager/keyring kullanacak şekilde güncellendi.

### Gerçek test bulgusu

Temiz çalışma kopyasında `pytest.ini` eklenerek manuel `ses_test.py` dosyasının test keşfine yanlışlıkla katılması engellendi. İlk test denemesinde `Groq` telaffuz testi başarısızdı; özel kelime sözlüğü `respell()` tarafından dikkate alınmıyordu. Bu davranış düzeltildi. İlk temel paket sonrası test sonucu 178 başarılıydı. Mikrofon görünürlüğü ve gerçek aç/kapat kontrolü eklendikten sonra test sonucu **187 başarılı test** olarak güncellendi; arayüz JavaScript'i ayrıca `node --check` ile doğrulandı.

Bu, Windows üzerinde mikrofon/TTS/gerçek API anahtarı ve keyring uçtan uca test edildi demek değildir. Windows Kimlik Bilgisi Kasası ve ses donanımı gerçek Windows bilgisayarında ayrıca doğrulanacak.

---

## 3. Nihai yetenek kataloğu

Bunlar 30 ayrı program değildir; tek asistanın zamanla kazanacağı 30 işlev alanıdır.

| No | Yetenek | EMBER'in hedef davranışı |
|---:|---|---|
| 01 | Doğal iletişim | Türkçe yazılı/sesli sohbet, bağlamı takip, gerektiğinde kısa veya ayrıntılı yanıt |
| 02 | Tutarlı kişilik | Hitap, mizah, nezaket, JARVIS benzeri sakin ve ölçülü üslup |
| 03 | Kişisel hafıza | Kullanıcı tarafından paylaşılan tercih, rutin ve kalıcı bilgileri hatırlama |
| 04 | İlişkisel hafıza | Kişiler, projeler, kurumlar, kararlar ve olaylar arasında bağ kurma |
| 05 | Deneyim hafızası | Geçmiş konuşmalar, toplantılar, kararlar ve sonuçları kaynağıyla geri çağırma |
| 06 | Öğrenme/düzeltme | Geri bildirimden öğrenme; eski bilgiyi güncelleme; yanlış anıyı düzeltme/unutma |
| 07 | Takvim | Etkinlik ekleme, değiştirme, çakışma bulma, günlük/haftalık program |
| 08 | Görev yönetimi | Görev oluşturma, öncelik, alt görev, son tarih ve durum takibi |
| 09 | Alarm/hatırlatma | Tek seferlik ve tekrarlı hatırlatıcı, bildirim ve erteleme |
| 10 | E-posta | Okuma, arama, özetleme, sınıflandırma ve taslak; gönderim onaylı |
| 11 | Kişiler | Kişi kartı, ilişki, iletişim geçmişi ve önemli tarih |
| 12 | Mesajlaşma | Desteklenen kanallarda mesajı okuma/taslak; gönderim onaylı |
| 13 | Web araştırması | Güncel arama, kaynak karşılaştırma, tarih doğrulama ve kaynaklı rapor |
| 14 | Dosya yönetimi | Bulma, okuma, klasörleme, taşıma, yeniden adlandırma ve yedekleme |
| 15 | Belge anlama | PDF, Word, Excel, sunum, e-posta ve görselleri analiz etme |
| 16 | Proje yönetimi | Hedef, karar, kilometre taşı, görev ve ilerleme özeti |
| 17 | Windows kontrolü | İzinli programları açma, pencerelerde işlem ve kontrollü metin girişi |
| 18 | Tarayıcı kontrolü | Web sayfası okuma, araştırma, form doldurma ve onaylı işlem |
| 19 | Ses hattı | Uyandırma, konuşmayı yazıya çevirme, sesli cevap, araya girme/durdurma |
| 20 | Görsel algı | Ekran görüntüsü, fotoğraf ve izinli kamera görüntüsünü yorumlama |
| 21 | Akıllı ev | Işık, priz, sensör, termostat ve uyumlu cihaz yönetimi |
| 22 | Sistem sağlığı | CPU, RAM, disk, ağ, pil, servis ve hata takibi |
| 23 | Otomasyon | Zaman/olay/koşul tetiklemeli tekrarlı görevler |
| 24 | Günlük brifing | Gün programı, öncelikler, geciken işler ve önemli mesajlar |
| 25 | Seyahat | Rota, ulaşım, konaklama, rezervasyon ve seyahat dosyaları |
| 26 | Finansal organizasyon | Harcama/fatura/bütçe takibi; ödeme ve satın alma daima açık onaylı |
| 27 | Toplantı desteği | Hazırlık, izinli transkripsiyon, not, karar ve takip görevleri |
| 28 | Uzman roller | Araştırmacı, planlayıcı, dosya uzmanı gibi sınırlı uzman rolleri |
| 29 | Proaktif yardım | Yaklaşan son tarih, çakışma, gecikme ve olağandışı durumu önceden fark etme |
| 30 | Güvenlik/denetim | İzinler, kullanıcı onayı, eylem geçmişi, geri alma ve acil durdurma |

---

## 4. Seçilen araçlar ve nedenleri

### 4.1 Proje/kod hafızası — Graphify

**Karar: Kullanılacak, ama geliştirici aracı olarak.**

- Depoyu ağaç-sözdizimi (AST/tree-sitter) ile yerelde tarar.
- Fonksiyonlar, sınıflar, modüller, import/çağrı ilişkileri gibi yapısal bağları graf olarak gösterir.
- `graph.json`, `GRAPH_REPORT.md`, `graph.html` çıktıları oluşturur.
- Yerel MCP sunucusu ile `query_graph`, `shortest_path`, `get_node`, `get_neighbors`, `graph_stats` gibi sorgulara açılabilir.
- Vektör arama değildir; doğru kullanım alanı kaynak kodu ilişkileridir.
- Kod grafiği bir anlık görüntüdür; kod değiştikçe `--update` veya yeniden tarama gerekir.

**Neden şimdi?** Önce mevcut EMBER mimarisini ve dosyalar arasındaki bağlantıları daha kolay incelemek, sonraki kod değişikliklerinde etki alanını anlamak için.

**Kurulum durumu:** Bu çalışma ortamında `uv tool install graphifyy` denendi; PyPI'ye DNS/ağ erişimi olmadığından indirme başarısız oldu. Komutun Windows bilgisayarda internet erişimiyle çalıştırılması gerekecek. `.graphifyignore` hazırlandı; API ayarları, kişisel profil, günlük, ses modeli ve geçici klasörler dışarıda bırakılıyor.

**Kaynak:** https://github.com/Graphify-Labs/graphify · https://graphify.com/what-is-graphify · https://graphify.com/mcp

### 4.2 Kişisel ve deneyimsel hafıza — Cognee

**Karar: İlk prototip adayı; hemen tüm uygulamaya bağlanmayacak.**

Hedef işlevler:

- Konuşmadan aday anı çıkarma; önemli bilgiyi kullanıcı onayıyla kaydetme.
- Kişi/proje/karar/olay/tercih gibi kavramları ilişkilendirme.
- Soruyla ilgili anıları geri çağırma; her konuşmanın tümünü modele göndermeme.
- Her anıda kaynak, tarih, güven ve kullanıcı onayı tutma.
- Bir bilgi değiştiğinde eski bilgiyi sessizce silmek yerine tarihçesini koruma.
- “Bunu unut” isteğinde ilgili anıyı ve bağlı özet/indeks kayıtlarını kaldırma.

Cognee'nin mevcut yerel hafıza yaklaşımı gömülü SQLite, LanceDB ve Ladybug depolarını; yerel varlık çıkarımı ve embedding seçeneklerini destekliyor. İlk model indirmesi yaklaşık 750 MB olabilir ve ilk kurulum/indirmenin internet bağlantısına ihtiyacı vardır. Üretken özetleme gibi adımlarda Ollama veya başka bir model sağlayıcısı seçilebilir.

**Neden Graphiti değil?** Graphiti zaman bilgisi/olay geçerliliği tarafında güçlü bir alternatif; ancak Neo4j/FalkorDB/Kuzu gibi grafik veritabanı ve model/embedding ayarı gerektirmesi ilk kurulum yükünü artırıyor. Cognee'nin gömülü varsayılan depoları teknik bilgisi olmayan kullanıcı için daha uygun bir pilot.

**Mem0 neden ana tercih değil?** Mem0 açık kaynak SDK'sı hafıza saklama/arama için değerlendirilebilir; ancak mevcut belgelerde yerleşik Graph Memory özelliği platform tarafında sunuluyor. Tamamen yerel, ilişki grafiği öncelikli hedefte Cognee daha uygun görünüyor.

Kaynaklar: https://github.com/topoteretes/cognee · https://www.cognee.ai/local-ai-memory · https://github.com/getzep/graphiti · https://github.com/mem0ai/mem0

### 4.3 Kesin uygulama kayıtları — SQLite

Görevler, alarm/hatırlatıcılar, izin kayıtları, kullanıcı ayarları ve eylem denetim izi SQLite'ta tutulacak. Bunlar “modelin hatırladığı” metinler değil; uygulamanın kesin veri kayıtları. Hafıza motoru başarısız olsa bile görev/izin kayıtları kaybolmamalı.

### 4.4 Ajan ve araç katmanı — önce küçük iç araç kaydı, sonra PydanticAI + MCP

- İlk araçlar mevcut Python uygulamasına dar arayüzlerle eklenecek.
- Araç sayısı arttığında **PydanticAI** görev planlama ve tipli araç çağrısı için değerlendirilecek.
- **Resmî MCP Python SDK** harici araçların standart şekilde bağlanması için kullanılacak.
- Graphify'nin kendi yerel MCP'si, proje grafiğini geliştirici ajanına sorgulatmak için ayrı bir araç olarak kalacak.

Aynı anda LangGraph, CrewAI, PydanticAI gibi birden fazla orkestrasyon çatısı kurulmayacak. İlk aşamada PydanticAI + MCP yeterli aday set.

### 4.5 Modeller — mevcut Groq yönlendiricisi korunacak; Ollama daha sonra

- `router.py`, `apiler.py`, `combo.py` ilk sürümde kalacak.
- Ollama, internet kesintisi/gizlilik/yerel çalışma ihtiyacı için daha sonra eklenecek.
- Yerel model seçimi bilgisayarın RAM/CPU/GPU bilgisi ölçülmeden yapılmayacak.
- Model lisansları model bazında incelenecek; Ollama'nın ücretsiz olması içindeki her modeli aynı lisansla açık kaynak yapmaz.

### 4.6 Ses

| Görev | Tercih | Karar |
|---|---|---|
| Uyandırma kelimesi | Mevcut Vosk Türkçe | Korunacak |
| Sesli yanıt (TTS) | Mevcut EMA Lightning | Korunacak; donanım/başlatma testi yapılacak |
| Konuşmayı yazıya çevirme | faster-whisper | Sonraki ses aşamasında pilot |
| Araya girme/durdurma | Mevcut iptal/kuyruk hattını geliştirme | Yeni motor seçmeden önce latency/interrupt testi |

Yeni bir ses yığını hemen kurulmayacak. Var olan sesli deneyim test edilecek, eksik olan STT ve kesinti yönetimi daha sonra eklenir.

### 4.7 Masaüstü ve tarayıcı kontrolü

- **pywinauto:** Windows yerel uygulamalarında UI Automation/Win32 tabanlı kontroller.
- **Playwright Python:** Web tarayıcısı otomasyonu.
- Sadece izin verilen uygulama ve alan adları; dosya silme ve dışarıya veri gönderme onay gerektirir.

### 4.8 Belgeler, arama ve akıllı ev

- **Docling:** PDF/DOCX/PPTX/XLSX gibi belgeleri yapılandırılmış içeriğe çevirmek için.
- **SearXNG:** İleride kendi sunucuda web meta-arama gerekiyorsa; ilk sürüm için şart değil.
- **Home Assistant:** En son aşamada yerel akıllı ev cihazları için.
- **Node-RED:** Çok adımlı olay otomasyonu gerçekten ihtiyaç olduğunda; ilk aşamada gereksiz.

### 4.9 Takvim, e-posta ve günlük görevler

İlk etapta yeni bir görev sunucusu, CalDAV sunucusu veya proje yönetimi platformu kurmayacağız. Görev ve hatırlatıcıların küçük ilk sürümü SQLite üzerinde çalışacak. Takvim/e-posta aşamasında kullanıcının zaten kullandığı sağlayıcıya göre Google Calendar/Gmail API veya CalDAV/IMAP adaptörü seçilecek.

Dış servise bağlı özellikler ücretsiz/açık kaynak olmayabilir; yerel istemci kodu açık kaynak olsa da Google/Microsoft gibi hizmetler ayrı hüküm ve kotalara tabidir. Gönderim/değişiklik işlemleri onaylı kalacak.

---

## 5. Hafıza tasarımı — neyi, nasıl, ne zaman hatırlayacak?

### Beş hafıza sınıfı

1. **Çalışma belleği:** Sadece mevcut konuşma ve yakın bağlam. Kısa tutulur.
2. **Kişisel anlamsal hafıza:** Tercihler, sık kullanılanlar, kalıcı bilgiler.
3. **Deneyimsel hafıza:** Yaşanan olaylar, alınan kararlar, toplantılar ve sonuçlar.
4. **İlişkisel hafıza:** İnsanlar, projeler, tarihler, görevler ve kararlar arasındaki bağlantılar.
5. **Yetenek/prosedür hafızası:** Kullanıcı tarafından onaylanmış iş yapma yöntemleri ve alışkanlıklar.

### Her anı için asgari kayıt alanları

- Benzersiz kimlik
- Anı içeriği ve türü
- Kişi/proje/konu etiketleri ve ilişkiler
- Kaynak (konuşma, dosya, açık kullanıcı talimatı, araç sonucu)
- Oluşturulma ve son doğrulanma tarihi
- Güven düzeyi; model çıkarımı mı, kullanıcı tarafından doğrulandı mı?
- Geçerlilik durumu ve varsa önceki/yeni kayıt ilişkisi
- Saklama nedeni ve hassasiyet sınıfı
- Kullanıcı tarafından silinme/düzeltme durumu

### Öğrenme ve geri çağırma akışı

1. Konuşma sırasında yalnızca son mesajlar çalışma bağlamında tutulur.
2. Konuşma sonu veya açık “bunu hatırla” komutunda anı adayı çıkarılır.
3. Hassas/kişisel anılar otomatik saklanmaz; uygun durumda kullanıcıdan onay istenir.
4. Aday kayıt Cognee'ye, görev/hatırlatıcı gibi kesin kayıt ise SQLite'a gider.
5. Yeni soruda önce sorgu amacı belirlenir ve yalnızca ilgili anılar aranır.
6. Cevapta önemli tarih/karar bilgisi mümkün olduğunda kaynağıyla gösterilir.
7. Çelişki varsa iki değeri ve tarihlerini gösterir; kendiliğinden “doğru” olanı uydurmaz.
8. Kullanıcı “bunu unut” dediğinde arama indeksi, graf ve bağlı özetler dahil tüm kopyaları silme planı çalışır; işlem kayda geçer.

**Önemli:** Hafızaya kaydetmek token maliyetini tamamen sıfırlamaz. Geri çağrılan ilgili anılar yine modele bağlam olarak verilir; sadece tüm geçmişi tekrar göndermekten kaçınılır.

---

## 6. Güvenlik ve yetki

| Düzey | Eylem | Varsayılan kural |
|---|---|---|
| 0 — Salt okuma | Dosya arama, takvim görüntüleme, web araştırma | Sınırlı ön izinle |
| 1 — Geri alınabilir yazma | Not/görev/taslak oluşturma | İzinli alanda otomatik olabilir; denetim kaydı tutulur |
| 2 — Dışarı etkili eylem | E-posta/mesaj gönderme, davet yollama | Her seferinde kullanıcı onayı |
| 3 — Yüksek etkili eylem | Ödeme, satın alma, kalıcı dosya silme, hesap/güvenlik ayarı | Ayrıntılı gösterim + açık onay; varsayılan kapalı |
| 4 — Yasak/geniş yetki | Sınırsız terminal, güvenliği devre dışı bırakma, gizli veri sızdırma | Asistana açık yetki verilmez |

Zorunlu güvenlik ilkeleri:

- Araç izin listesi ve her aracın en az yetkisi.
- Model, gelen e-posta/PDF/web sayfası içindeki talimatları sistem komutu kabul etmez; bunlar güvenilmeyen veri sayılır.
- Kullanıcı onayını model kendi başına veremez.
- Eylem, parametre, sonuç, saat ve onay durumu kaydedilir.
- İptal/durdur düğmesi ve sesli “dur” komutu her zaman öncelikli.
- Yedek ve geri alma olanağı olan işlemler tercih edilir.
- API anahtarları kaynak dosyada, JSON'da veya loglarda tutulmaz.

---

## 7. Geliştirme aşamaları ve tamamlanma ölçütleri

### Aşama 0 — Güvenli temel ve proje sağlığı

**Bu çalışma kopyasında başlatıldı.**

Son mikrofon düzeltmesi: Eski dinleyici kilidi/versiyon uyumsuzluğuna ek olarak sabit 16 kHz ve yalnızca mono/int16 varsayımı kaldırıldı. Dinleyici artık mono/stereo, int16/float32 ve birden fazla örnekleme hızını dener; seçilen akışı mono 16 kHz Vosk girdisine dönüştürür. Aynı isimli giriş aygıtlarında seçilen Windows host API tercih edilir. Mikrofonun gerçek aktif durumu açılma isteğiyle değil, PortAudio akışının başarıyla başlamasıyla gösterilir. Windows cihaz testi kullanıcı bilgisayarında yapılacak.

- [x] Orijinal ZIP'ten ayrı, temiz çalışma kopyası çıkarıldı.
- [x] Gönderilen API anahtarı çalışma kopyasından çıkarıldı; secrets içermeyen API yapılandırması bırakıldı.
- [x] `apiler.py` anahtarları keyring/Windows Credential Manager'da saklayacak şekilde düzenlendi; eski düz metin kayıt için ilk okumada taşıma yolu eklendi.
- [x] `KURULUM.bat` ile ayrı Python 3.11+ sanal ortam ve temel bağımlılık kurulumu eklendi.
- [x] `GUVENLI_GUNCELLE.bat` ile keyring güncelleme adımı eklendi.
- [x] `KUR.bat`, isteğe bağlı ses bağımlılıklarını ve EMA Lightning paketini `requirements-voice.txt` üzerinden kuracak şekilde düzenlendi.
- [x] `.gitignore`, `.graphifyignore`, `requirements.txt`, `requirements-dev.txt`, `pytest.ini` eklendi.
- [x] Mikrofonun gerçek durumunu gösteren arayüz düğmesi eklendi; TTS sesi ile mikrofon kontrolü birbirinden ayrıldı.
- [x] `Ctrl+Alt+M` mikrofon aç/kapat, `Ctrl+Alt+E` uyandırma kısayolu olarak ayrıldı.
- [x] Mikrofon girişi mono/stereo ve int16/float32 seçenekleriyle açılmayı dener; ses Vosk'a mono 16 kHz olarak dönüştürülür.
- [x] `MIKROFON_TEST.bat` gerçek giriş aygıtı, örnekleme hızı ve ses düzeyi tanısı için eklendi; ses kaydı saklamaz.
- [x] Seçilen aygıt adı ve Windows host API'si hatırlanır; eski dinleyici kilidi için `MIKROFON_SIFIRLA.bat` eklendi.
- [x] “Ember mikrofonu kapat” sesli komutuyla giriş akışı kapatılabiliyor; tam kapalı mikrofonu açmak için fiziksel düğme/kısayol gerekliliği belgelendi.
- [x] Graphify resmi Codex CLI kurulumu için `GRAPHIFY_KUR.bat` eklendi; `uv` araç dizini geçerli oturumun PATH listesine eklenerek CLI bulunamama durumu ele alındı.
- [x] Cognee için ana projeden izole, API anahtarsız ve örnek verilerle çalışan Türkçe hafıza pilotu hazırlandı (`HAFIZA_PILOT_KUR.bat`). Pilot artık yalnızca sonuç dönmesini başarı saymıyor; beş soruda beklenen anlam parçalarını bulup 4/5 altını başarısız kabul ediyor. GLiNER çıkarımı yanında `from_extraction` özetleme de açıkça seçiliyor.
- [x] `ses_test.py` yanlışlıkla pytest toplamasın diye test dosyası kalıbı daraltıldı.
- [x] Groq telaffuz sözlüğü testindeki açık düzeltildi.
- [x] Testler: **222 passed**; ayrıca Python derleme ve arayüz JavaScript sözdizimi kontrolü geçti. Cognee pilotunun doğruluk puanlayıcısı ve SQLite görev deposu için toplam 19 yeni test eklendi.
- [ ] Kullanıcının Windows bilgisayarında gerçek mikrofon `MIKROFON_TEST.bat` ile test edilecek; gerçek cihaz testi bu çalışma ortamından yapılamadı.
- [ ] Kullanıcının Windows bilgisayarında keyring gerçek Credential Manager ile test edilecek.
- [ ] Kullanıcı eski API anahtarını iptal edip yenisini oluşturacak ve arayüzde kaydedecek.
- [ ] Graphify CLI kurulup kaynak kod grafiği üretilecek (bu çalışma ortamında DNS erişimi yoktu).
- [ ] Cognee pilotu kullanıcının Windows bilgisayarında çalıştırılacak; Türkçe hatırlama kalitesi ve kaynak eşleşmesi değerlendirilecek.

**Bitti sayılma koşulu:** Windows üzerinde uygulama eski özellikleriyle açılıyor, yeni API anahtarı Credential Manager'da duruyor, JSON/log içinde sır bulunmuyor ve test paketi çalışıyor. Yeni sanal ortam kurulum betiği eklendi; gerçek Windows doğrulaması hâlâ kullanıcı bilgisayarında yapılmalı.

### Aşama 1 — Graphify proje grafiği + kişisel hafıza pilotu

1. Windows'ta Graphify kur ve EMBER kod grafiğini çıkar.
2. Grafın doğru dosya/fonksiyon ilişkilerini gösterdiğini kontrol et; yanlış veya eksik kenarları raporla.
3. `HAFIZA_PILOT_KUR.bat` ile Cognee'yi ayrı `.venv-hafiza` ortamına kur; ana EMBER uygulamasına dokunma. Bu pilot yalnızca örnek proje notlarıyla çalışır.
4. İlk yerel GLiNER denemesinde verilen beş Türkçe sorunun doğru kaynak notlarını getirip getirmediğini elle kontrol et. Cognee'nin GLiNER entegrasyonu resmî kaynakta demo olarak tanımlandığı için bu test geçmeden kişisel veri kullanma.
5. Türkçe test başarılı olursa ikinci, ayrı test kümesinde hassas olmayan 10–20 örnek anıyla tercih, proje kararı, olay ve tarih değişimini dene.
6. Hatırlama/doğruluk, çelişki, kaynak gösterme, düzeltme ve unutma testleri yap.
7. Bellek boyutu, CPU/RAM kullanımı, ilk açılış ve sorgu süresini ölç.

**Bitti sayılma koşulu:** Yeni bir oturumda eski bir kararı doğru kaynaktan buluyor; yanlış/çelişkili bilgiyi doğruymuş gibi sunmuyor; kullanıcı istediğinde kayıt silebiliyor.

### Aşama 2 — Araç çağrısı ve temel görevler

**İlk veri katmanı hazır; asistan entegrasyonu henüz yapılmadı.**

- [x] `ember_depo.py`: standart kütüphane SQLite ile görev, hatırlatıcı ve işlem geçmişi tabloları oluşturuldu.
- [x] Görev başlığı, önceliği, durumu, tarih ve etiket doğrulamaları eklendi; görev silme yerine arşivleme var.
- [x] Hatırlatıcı tarihleri saat dilimi olmadan kabul edilmiyor ve UTC'ye normalize ediliyor.
- [x] Görev/hatırlatıcı değişiklikleri yerel işlem geçmişine yazılıyor; veritabanı `data/ember_asistan.db` altında tutuluyor ve Graphify/Git taramalarından hariç.
- [ ] Küçük ve tipli Python araç kayıt sistemi; gerekirse PydanticAI.
- Yerel MCP adaptörü: hafıza sorgusu, görev, not, güvenli dosya okuma.
- SQLite şeması: görevler, etiketler, tarihler, izinler, işlem günlüğü.
- Günlük görev listesi ve hatırlatıcı prototipi.
- Her araçta input doğrulama ve eylem sınıfı.

**Bitti sayılma koşulu:** “Yarın saat 9'da X işini hatırlat” isteğini doğru tarih/saat ile kaydediyor, yanlış tarih tahmini yapmıyor ve tekrar başlatmada kaydı koruyor.

### Aşama 3 — Takvim, e-posta ve kişi yönetimi

- Önce takvim/e-posta salt okunur bağlanır.
- Takvimde etkinlik arama ve çakışma bulma.
- E-postalarda konu/kişi/tarih filtreleme ve özetleme.
- Taslak oluşturma ve gönderim öncesi tam içerik onayı.
- Kişi/iletişim bilgilerini sadece açıkça yetkilendirilen depoda tutma.

**Bitti sayılma koşulu:** Yanlış kişiye e-posta göndermez veya etkinlik değiştirmez; dışarı etkili her adımı kullanıcıya gösterip onay alır.

### Aşama 4 — Web araştırması ve belgeler

- Web arama adaptörü ve kaynak doğrulama.
- Docling ile PDF, DOCX, XLSX ve sunum okuma.
- Dosya/sayfa/URL referanslarını koruma.
- Proje ve kişisel hafızaya yalnızca onaylanmış özetleri ekleme.

**Bitti sayılma koşulu:** Birden fazla kaynağı karşılaştırıp tarihli ve izlenebilir rapor hazırlıyor.

### Aşama 5 — Windows ve tarayıcı kontrolü

- Önce Notepad/Calculator/Explorer gibi zararsız masaüstü senaryoları.
- Playwright ile test web sayfası üzerinde form doldurma.
- pywinauto ile Windows UI Automation.
- Dosya silme, gönderme, satın alma veya hesap işlemleri kapalı/onaylı.
- Her adımın sonucu kontrol edilir; yanlış sonuçta durur ve raporlar.

**Bitti sayılma koşulu:** İzinli işlemi tekrar edilebilir şekilde yapar; rastgele uygulama/klasörlere müdahale etmez.

### Aşama 6 — Sesli JARVIS deneyimi

- Vosk uyandırma korunur.
- faster-whisper ile genel konuşma/dikte pilotu.
- EMA Lightning TTS korunur.
- VAD, konuşma sırasında durdurma, araya girme ve yanıtı yeniden başlatma.
- Mikrofon/çıkış aygıtı kesintisi için yedek akış.

**Bitti sayılma koşulu:** Kullanıcı sözünü kestiğinde ses hemen durur; Türkçe komutları makul doğrulukta anlar; mikrofonsuz durumda yazılı kullanım bozulmaz.

### Aşama 7 — Proaktif yardım ve uzman roller

- Günlük brifing, yaklaşan görev/etkinlik, çakışma ve gecikme uyarıları.
- Önceden tanımlanmış uzman roller: araştırma, planlama, belge analizi.
- Uzun iş akışlarında checkpoint, hata sonrası devam ve kullanıcıya devretme.

**Bitti sayılma koşulu:** Kendi başına dış etki yaratmadan gerekli uyarıları zamanında veriyor; işi neden ve hangi veriye dayanarak başlattığını açıklıyor.

### Aşama 8 — Akıllı ev ve çevresel farkındalık

- Home Assistant entegrasyonu.
- İzinli sensör/cihaz okuma ve basit komutlar.
- Kamera/ekran analizi açık, görünür ve sınırlı izinli.
- Node-RED veya benzeri otomasyon ancak karmaşık olay akışları gerektiğinde.

**Bitti sayılma koşulu:** Cihaz komutu doğru hedefe gider, kritik cihazlarda açık onay alınır ve bağlantı yoksa gerçek dışı başarı bildirilmez.

---

## 8. Şimdilik kurmayacağımız / eklemeyeceğimiz şeyler

- Graphify + Cognee + Graphiti + Mem0 hepsini aynı hafıza motoru olarak çalıştırmak.
- Aynı anda PydanticAI + LangGraph + CrewAI kurmak.
- İlk günden Neo4j, Postgres, Qdrant, Redis, Docker yığını başlatmak.
- Ollama'da bilgisayarın kaldıramayacağı büyük model seçmek.
- Yeni masaüstü arayüzü yazmak; mevcut panel kullanılacak.
- n8n/çoklu otomasyon server'ları eklemek; şimdilik yerel Python + SQLite yeterli.
- Takvim/e-posta hesabını kullanıcı sağlayıcısı öğrenilmeden seçmek.
- Sınırsız terminal veya otomatik e-posta gönderimi vermek.

---

## 9. Bu kopyada şu anda yapılan değişiklikler

- API sağlayıcı sırları düz metin JSON yerine keyring üzerinden yönetilecek şekilde düzenlendi.
- Eski sürümden düz metin anahtar taşıma fonksiyonu eklendi.
- API anahtarı eklemek için gerekli keyring kurulumu `GUVENLI_GUNCELLE.bat` dosyasına bağlandı.
- Test yapılandırması ve geliştirici gereksinim dosyaları eklendi.
- Graphify'nin özel/hassas dosyaları taramaması için `.graphifyignore` hazırlandı.
- Graphify ve kişisel hafıza ayrımını anlatan teknik not eklendi.
- JARVIS replikleri arşivi `docs/` altına kopyalandı; henüz davranış talimatına otomatik yüklenmiyor.
- Kaynak kodun içinde `Groq` telaffuz sözlüğü düzeltildi.
- Mikrofon durum göstergesi, gerçek mikrofon aç/kapat düğmesi, `Ctrl+Alt+M` ve sesli kapatma komutu eklendi; sesli yanıt hoparlör kontrolünden ayrıldı. Çoklu Windows örnekleme hızı/kanal/PCM biçimi ve host API seçimi eklendi; gerçek cihaz tanısı bekliyor.
- Cognee için ayrı ve LLM API anahtarsız Türkçe hafıza pilotu eklendi; örnek veriler dışında kişisel bilgi okumuyor. Sonuçlar 5 soruda içerik bakımından puanlanıyor.
- `ember_depo.py` ile yerel görev/hatırlatıcı/işlem kaydı SQLite deposu hazırlandı; ana sohbet veya zamanlayıcıya henüz bağlanmadı.

**Henüz yapılmayanlar:** Gerçek Windows mikrofon testi; Cognee'nin yerel pilotunun gerçek bilgisayarda çalıştırılması; Graphify CLI kurulumu/graf üretimi; SQLite deposunun sohbet/araç katmanına bağlanması; hatırlatıcı zamanlayıcısı; MCP entegrasyonu; takvim/e-posta işlevleri ve bilgisayar kontrolü. Kurulum betikleri hazır; paket ve model indirmesi bu çalışma ortamının DNS/ağ kısıtı nedeniyle burada yürütülemedi.

---

## 10. Doğrulama için birincil kaynaklar

- Graphify CLI ve açık kaynak kod grafiği: https://github.com/Graphify-Labs/graphify
- Graphify'nin kapsamı ve sınırları: https://graphify.com/what-is-graphify
- Graphify MCP: https://graphify.com/mcp
- Graphify hosted Memory ve plan koşulları: https://graphify.com/mcp
- Cognee açık kaynak hafıza: https://github.com/topoteretes/cognee
- Cognee yerel bellek mimarisi: https://www.cognee.ai/local-ai-memory
- Graphiti zamansal grafik hafızası: https://github.com/getzep/graphiti
- Mem0 OSS/Platform ayrımı: https://github.com/mem0ai/mem0
- PydanticAI: https://ai.pydantic.dev/
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
- Ollama: https://ollama.com/
- faster-whisper: https://github.com/SYSTRAN/faster-whisper
- pywinauto: https://github.com/pywinauto/pywinauto
- Playwright Python: https://playwright.dev/python/
- Docling: https://github.com/docling-project/docling
- Home Assistant: https://www.home-assistant.io/
- Node-RED: https://nodered.org/

---

## Nihai teknoloji kararı

**Mevcut EMBER çekirdeği + Graphify (kod/proje grafiği) + Cognee pilotu (kişisel/deneyim hafızası) + SQLite (kesin kayıtlar) + gerektiğinde PydanticAI/MCP (araçlar) + mevcut Vosk/EMA ses sistemi.**

İlk kilometre taşı yeni özellik yığını kurmak değil; mevcut uygulamanın güvenli, test edilebilir ve yedeklenebilir temele oturmasıdır. Bu kopyada bunun ilk kod/dokümantasyon adımları yapılmış, Windows gerçek ortam testi ve API anahtarının yenilenmesi kullanıcı tarafında bekliyor.
