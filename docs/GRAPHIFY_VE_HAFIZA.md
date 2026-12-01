# Graphify ve EMBER hafızası

## Graphify tam olarak ne yapıyor?

Hatırladığın proje **Graphify-Labs/graphify** (PyPI paketi `graphifyy`, komutu `graphify`). Bu açık kaynak araç, bir yazılım deposunu düğümler ve ilişkiler içeren sorgulanabilir bir bilgi grafiğine dönüştürüyor. Kaynak kodu tree-sitter/AST ile yerel olarak analiz eder; fonksiyonlar, sınıflar, çağrılar, import'lar ve dosyalar arasındaki bağlantıları çıkarır. Güncel v8 README'sine göre kod analizi LLM kullanmadan ve kodu makineden çıkarmadan yapılır. Doküman, PDF, görsel ve video gibi kod dışı kaynaklarda ise anlamsal analiz için asistanın modeli veya ayrıca yapılandırılan model sağlayıcısı devreye girebilir. Çıktılar `graphify-out/graph.json`, `GRAPH_REPORT.md` ve `graph.html` olur. İstenirse yerel MCP sunucusu üzerinden grafiği sorgulatmak da mümkündür.

Graphify'nin önemli sınırları:

- Bu, **kod tabanı/proje hafızasıdır**. Kullanıcının günlük hayatını, kişisel tercihlerini ve tüm sohbetlerini otomatik olarak hatırlayan genel bir hafıza değildir.
- Graphify klasik vektör indeksine dayanmaz; açık yapısal ilişkileri ve bunların izlenebilir yollarını sorgular. Bu nedenle anlamsal kişisel günlük hafızasının yerine geçmez.
- Kod grafiği yerel kurulabilir ve Apache-2.0 lisanslıdır. Graphify Cloud'daki Wiki/Memory/PR özellikleri farklı, barındırılan bir üründür; yerel açık kaynak CLI ile aynı şey değildir.
- Kod değiştikçe üretilen grafiğin güncellenmesi gerekir.
- Kaynak kodu yerel işlenir. Belgeler ve medya için daha zengin anlamsal çıkarım kullanılırsa mevcut yapay zekâ aracının/model sağlayıcısının veri işleme koşulları devreye girebilir.

Resmî kaynaklar:

- https://github.com/Graphify-Labs/graphify (güncel v8 README ve kurulum komutları)
- https://graphify.com/what-is-graphify
- https://graphify.com/mcp

### Güncel Codex kurulumu

Resmî depodaki güncel talimatlar doğrultusunda Windows/Codex için:

1. `scripts/windows/GRAPHIFY_KUR.bat` dosyasını çalıştır. Önce `uv` kurulu olmalı; değilse Windows Terminal'de `winget install astral-sh.uv` komutunu çalıştırıp terminali yeniden aç.
2. Betik resmi PyPI paketini `uv tool install graphifyy` ile ayrı bir araç ortamına kurar. Paket adı `graphifyy` (iki y); `graphify` CLI komutudur.
3. Betik yalnızca bu projeye `graphify install --project --platform codex` becerisini kaydeder.
4. Codex'i bu proje klasöründe açıp Codex'e `$graphify .` yaz. Bu PowerShell komutu değildir.
5. `graphify-out/` içindeki graf ve raporu kontrol et.

Graphify'nin sürüm ve platform talimatları değişebileceğinden kurulum öncesinde resmî README'yi kontrol et. Codex entegrasyonu proje kapsamlı tutulur; kullanıcı geneline gereksiz beceri kurulmaz.

## EMBER'de Graphify'nin rolü

Graphify'yi EMBER'in **kendi kodunu ve mimarisini hatırlaması** için kullanacağız. Örneğin:

- Sesli uyandırma hangi dosyada başlıyor?
- `app/ember.py` ile `app/router.py` nasıl bağlanıyor?
- Hangi testler API yönlendiricisini kapsıyor?
- Bir fonksiyon değişirse hangi bileşenler etkilenebilir?

Bu sayede her geliştirme oturumunda bütün kaynak kodunu tekrar baştan okumak yerine ilgili düğümleri ve yolları sorgulayabiliriz.

### Gizlilik filtresi

`.graphifyignore` içine şu alanları ekledim: API ayarları, kişisel profil, günlükler, durum dosyaları, Vosk model dosyaları, önbellek ve ZIP yedekleri. Graphify taramasında bunlar grafiğe alınmamalı. Kişisel profil ve API sırları hiçbir zaman Graphify'ye gönderilmemeli.

## Graphify'yi kurma

Graphify kurulumunu bu oturumun çalışma ortamında denedim; paket sunucusuna DNS/ağ erişimi olmadığı için CLI kurulamadı. Proje dosyaları ve gizlilik filtresi hazırlandı. İnternet erişimi olan Windows bilgisayarında:

1. Python ortamında `uv` kurulu olmalı.
2. Komut satırında `uv tool install graphifyy` çalıştır. Resmî README, Windows için `winget install astral-sh.uv` seçeneğini de gösteriyor.
3. Codex kullanıyorsan proje klasöründe `graphify install --project --platform codex` çalıştır. Bu, beceriyi yalnızca EMBER projesine kaydeder.
4. Codex'i bu klasörde açıp Codex isteminde `$graphify .` komutunu ver. Bu bir PowerShell komutu değil; Codex'e verilen beceri komutudur.
5. Graphify'nin oluşturduğu `graphify-out/` klasöründeki `graph.json`, `GRAPH_REPORT.md` ve `graph.html` dosyalarını kontrol et. Kişisel profil veya API bilgisi görünürse grafiği kullanma, ignore kurallarını düzelt.

Graphify'nin yerel MCP sunucusunu daha sonra EMBER'in araç katmanına bağlamak için resmi README'deki `uv tool install "graphifyy[mcp]"` seçeneğini ve `graphify-mcp` komutunu değerlendireceğiz. CLI becerisi kurulması MCP bağlantısı kurulduğu anlamına gelmez; bunlar iki ayrı entegrasyondur. Bu bir geliştirme aracı; EMBER'in son kullanıcıda çalışması için zorunlu paket olmayacak.

## Kişisel hafıza ayrı olacak

EMBER'in seninle ilgili uzun süreli hafızasını Graphify'nin yerine koymayacağız. Bunun için **Cognee'yi ilk prototip adayı** olarak tutuyorum:

- konuşma ve notlardan kişi/proje/olay/tercih gibi bilgileri çıkarma;
- bu bilgiler arasındaki ilişkileri grafik olarak tutma;
- gerektiğinde sadece ilgili anıları geri çağırma;
- yeni bilgi eskisini değiştirdiğinde geçmişi ve kaynağı koruma;
- kullanıcı isteğiyle düzeltme ve unutma.

Cognee'nin yerel kurulumunda gömülü SQLite, LanceDB ve Ladybug depoları; yerel GLiNER çıkarımı ve fastembed seçenekleri bulunuyor. Resmî belgelerde GLiNER CPU çalışma paketleri için yaklaşık 800 MB kurulum ve model için yaklaşık 750 MB ilk indirme belirtiliyor; ilk kullanımda internet gerekir. API anahtarı olmadan metin ekleme ve geri çağırma yerel yapılabilir. Ancak açık kaynak GLiNER entegrasyonu Cognee tarafından demo olarak tanımlanıyor; üretim düzeyi çıkarım daha yüksek doğruluk sağlayan kurumsal sürüm olarak belirtilmiş. Bu nedenle Türkçe doğruluğunu gerçek sorularla ölçmeden kullanıcının kişisel verilerini bu sisteme taşımayacağız. Özetleme/üretme gibi LLM gerektiren işler için Ollama üzerinden yerel model bağlama seçeneği var.

Bu projeye özel deneme `scripts/windows/HAFIZA_PILOT_KUR.bat` ve `app/hafiza_pilot/` içinde hazırlandı. Pilot ayrı `.venv-hafiza` kullanır; kendi verisini `app/hafiza_pilot/veri/` altında tutar, LLM API anahtarlarını boşaltır ve yalnızca örnek EMBER proje notlarını okur. `remember()` çağrısında `extractor="gliner_demo"`, `summary_method="from_extraction"` ve `self_improvement=False` seçilerek LLM tabanlı üretim/özetleme devreden çıkarılır; yerel embedding yine model indirmesi gerektirir. Pilot ana sohbet motoruna henüz bağlanmamıştır. İlk kurulum internetten paket/model indirir. Cognee'nin GLiNER kurucusu sürüm, işletim sistemi ve süre gibi anonim teknik kurulum telemetrisi gönderebileceğini belirtiyor; test içeriği bu olaya eklenmiyor. Bu nedenle denemede gerçek kişisel veri kullanılmayacak ve sistem tamamen ağsız/telemetrisiz olarak tanımlanmayacak.

Resmî kaynaklar:

- https://github.com/topoteretes/cognee
- https://www.cognee.ai/local-ai-memory

Graphiti de zamana bağlı bilgi değişimlerini temsil etmek için güçlü bir alternatif. Ancak Neo4j/FalkorDB/Kuzu gibi bir grafik veritabanı ve varsayılan kurulumda OpenAI tabanlı model/embedding ayarları gerektirmesi başlangıç için daha ağır. Gerekirse ileride Cognee pilotuyla karşılaştırırız.

- https://github.com/getzep/graphiti

Mem0'ın güncel açık kaynak SDK'sında yerel hafıza var; fakat yerleşik graph memory özelliği mevcut dokümantasyonda Platform'a ait gösteriliyor. Bu yüzden tamamen yerel ve açık kaynak graph hafıza hedefimizde ana tercih değil.

- https://github.com/mem0ai/mem0

## Sonuç: üç katman, üç ayrı görev

| Katman | Araç | Ne hatırlayacak? |
|---|---|---|
| Proje/kod grafiği | Graphify | EMBER'in kaynak kodu, bileşenleri, bağımlılıkları ve test ilişkileri |
| Kişisel/deneyimsel hafıza | Cognee (pilot) | Kullanıcı tercihleri, konuşmalardan çıkarılan anılar, projeler, kararlar ve olaylar |
| Kesin kayıt/işlem verisi | SQLite | Görevler, hatırlatıcılar, izinler, zamanlar ve işlem denetim kaydı |

Bu üçü birbirinin alternatifi değildir. İlk önce Graphify ile proje yapısını anlamlandıracağız; kişisel hafızayı ayrıca küçük bir Cognee denemesiyle doğrulayacağız.


## Son doğrulama notu — 24 Kasım 2026

- `scripts/windows/GRAPHIFY_KUR.bat`, `uv tool dir --bin` ile uv araç dizinini yalnızca betik oturumunun PATH listesine ekler; böylece yeni kurulan `graphify.exe` aynı betik içinde bulunabilir.
- Cognee pilotu artık `remember()` aşamasında `summary_method="from_extraction"` seçer ve sonuçları içerik bazında puanlar. Beş sorudan en az dördü doğru anlam parçalarını döndürmezse başarısız çıkış kodu verir; ana EMBER'e bağlanmaz.
- Bu çalışma ortamında internet/PyPI erişimi bulunmadığından Graphify CLI ve Cognee model paketi kurulu değildir; kurulum Windows bilgisayarında yapılmalıdır.
