# EMBER — Cognee Türkçe hafıza pilotu

Bu klasör, Cognee'nin EMBER'e bağlanmadan önce küçük ve güvenli bir testte denenmesi içindir.

## Ne yapar?

- Yalnızca `cognee_turkce_pilot.py` içindeki örnek EMBER notlarını kullanır.
- Kullanıcının `profil.txt`, konuşma geçmişi veya `app/data/apiler.json` dosyalarını okumaz.
- Cognee'yi ana `.venv` ortamından ayrı olan `.venv-hafiza` içine kurar.
- Kendi verisini `app/hafiza_pilot/veri/` içinde tutar.
- `LLM_API_KEY`, `OPENAI_API_KEY` ve diğer yaygın API anahtarlarını işlem ortamından kaldırır.
- Yerel GLiNER demo çıkarıcısı ve yerel embedding akışını dener. `summary_method="from_extraction"` ile çıkarılan bilgilerden özetleme seçilir; LLM API ile cevap üretmez.
- İlk kurulumda internet üzerinden paket/model indirilir. Cognee'nin GLiNER kurucusu anonim teknik kurulum telemetrisi (ör. sürüm, işletim sistemi ve süre) bildirebilir; içerik/metinlerin bu olaya eklenmediği belirtilir. Tamamen ağsız/telemetrisiz olduğu iddia edilmez.

## Nasıl başlatılır?

Proje ana klasöründeki `scripts/windows/HAFIZA_PILOT_KUR.bat` dosyasına çift tıkla. İlk çalıştırma Cognee paketlerini ve yerel modelleri indirebilir. Resmî kurulum notlarında CPU çalışma paketleri için yaklaşık 800 MB disk kullanımı ve GLiNER modeli için yaklaşık 750 MB model alanı belirtilir; kurulum/ilk kullanımda internet bağlantısı ve toplamda en az 1.5 GB boş alan ayırmak iyi olur.

## Sonucu nasıl değerlendireceğiz?

Beş Türkçe sorunun her birinde beklenen anlam parçaları otomatik olarak kontrol edilir. En az 4/5 soru beklenen bilgiyi içermelidir. Yalnızca alakasız bir kayıt dönmesi başarı sayılmaz; örneğin Graphify sorusuna Vosk notu dönerse soru başarısızdır. Bu puanlama ön testtir; sonuçlar yine insan tarafından incelenmelidir.

Bu deneme üretim hafızası değildir. Türkçe sonuçlar yeterince doğru değilse Cognee'yi ana EMBER'e bağlamayacağız; farklı yerel çıkarıcı, Ollama destekli çıkarım veya başka hafıza motoru seçeneklerini karşılaştıracağız.

## Veri temizliği

Pilot verileri ana uygulamanın `app/data/` klasörüne yazılmaz. Deneme bitince `app/hafiza_pilot/veri/` klasörünü silerek bu testin verisini ve indirilen pilot model önbelleğini kaldırabilirsin. `.venv-hafiza/` klasörü ise ayrıca silinirse pilot Python ortamı da kaldırılır.
