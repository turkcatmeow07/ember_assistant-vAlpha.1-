# EMBER mikrofon görünürlüğü ve kontrolü

## Arayüzdeki durumlar

- **Mikrofon kapalı (gri):** Vosk mikrofon akışı kapalıdır; EMBER ses almaz.
- **Uyandırma bekleniyor (yeşil):** Mikrofon akışı açıktır. Ses, yerel Vosk modeli tarafından yalnızca "Ember" uyandırma sözünü bulmak için işlenir.
- **Komut dinleniyor (mavi):** Uyandırma sözü algılanmıştır; kısa komut penceresi açıktır veya yeni komut işlenmektedir.
- **Mikrofon hatası (turuncu):** Giriş aygıtı, izin, Vosk paketi veya model kaynaklı hata vardır. Araç hata halinde mikrofonu açık bırakmaz.

Hoparlör simgesi yalnızca EMBER'in sesli cevaplarını (TTS) açıp kapatır. Mikrofon düğmesinden ayrıdır.

## Kontroller

- Arayüzün üst çubuğundaki Mikrofon düğmesi: gerçek mikrofon akışını aç/kapat.
- `Ctrl+Alt+M`: mikrofon akışını aç/kapat.
- `Ctrl+Alt+E`: EMBER'i uyandır; ardından gelen söz komut kabul edilir.
- "Ember mikrofonu kapat" veya "Ember dinlemeyi kapat": açık mikrofon akışını kapat.
- "Ember mikrofonu aç": yalnızca mikrofon zaten açıkken algılanabilir; bu durumda açık durumunu teyit eder.
- EMBER penceresi kapatıldığında mikrofon kontrol dosyası da kapalıya alınır; eski oturumdan kalan açık istek yeni oturumda otomatik başlatılmamalıdır.

## Önemli fiziksel sınır

Mikrofon tamamen kapalıyken onu sesli komutla tekrar açmak mümkün değildir; kapalı mikrofon ses duyamaz. Tekrar açmak için arayüz düğmesi veya `Ctrl+Alt+M` gerekir. Sesli uyandırma kullanmak istendiğinde yeşil "Uyandırma bekleniyor" durumu açık kalmalıdır.

## Windows ses sürücüsü uyumluluğu

Windows aygıtları aynı giriş biçimini desteklemeyebilir. Yeni dinleyici şu seçenekleri sırayla dener:

- önce aygıtın yerel örnekleme hızı, ardından 48 kHz, 44.1 kHz, 32 kHz, 22.05 kHz ve 16 kHz;
- mono (tek kanal), desteklenmiyorsa stereo (iki kanal);
- `int16`, desteklenmiyorsa `float32` giriş.

Hangi biçim açılırsa açılsın, stereo ses mono'ya ve Vosk için 16 kHz PCM'e dönüştürülür. Arayüzdeki Mikrofon düğmesi yalnızca `RawInputStream` gerçekten açıldıktan sonra aktif durum gösterir. Giriş aygıtı, örnekleme hızı, kanal ve ses biçimi düğmenin üzerine gelindiğinde teknik ayrıntıda görünür.

## Mikrofonu elle tanılama

1. EMBER'i tamamen kapat.
2. `scripts/windows/MIKROFON_TEST.bat` dosyasını çalıştır.
3. Listelenen giriş aygıtlarını incele. Doğru mikrofon numarasını gir; Enter varsayılanı seçer.
4. Beş saniye boyunca normal sesle konuş. Program ses kaydı saklamaz; yalnızca RAM'deki ses düzeyini ölçer.
5. `[BAŞARILI]` ve sıfırdan büyük ses düzeyi görürsen seçilen aygıt adı ve Windows ses sürücüsü `app/data/mikrofon_ayarlari.json` içine kaydedilir. Ses kaydı, metin veya kişisel içerik yazılmaz.
6. Ardından EMBER'i aç ve Mikrofon düğmesine bas.

Aygıt yanlış seçildiyse `scripts/windows/MIKROFON_TEST.bat` dosyasını yeniden çalıştırıp doğru numarayı seç. Eski bir EMBER dinleyicisi kilitli kalmışsa önce `scripts/windows/MIKROFON_SIFIRLA.bat`, sonra `EMBER.bat` çalıştır.

**Test çıktısının tamamı ayrıca `app/data/mikrofon_tani.log` içine yazılır; konuşmanın kendisi kaydedilmez. Bu dosyayı destek için paylaşabilirsin.

Test çıktısının yorumu:**

- Hiç giriş aygıtı listelenmiyorsa: Windows/PortAudio sürücü görünürlüğü veya izin sorunu olabilir.
- Akış açılıyor ama ses seviyesi sıfıra yakınsa: yanlış aygıt, Windows giriş seviyesi, donanım sessize alma veya izin kontrol edilmeli.
- Bir aygıt ve seviye görünüyorsa ancak EMBER uyandırmıyorsa: sorun mikrofon donanımı değil, Vosk modeli/uyandırma algısı veya dinleyici akışındadır.
- Bu test başarılı ama EMBER açılmıyorsa: `app/data/uyanici.log` ve `app/data/arayuz.log` dosyaları tanı için kullanılabilir.

## Veri akışı

Ham mikrofon sesi Vosk tarafından yerel bilgisayarda işlenir. Uyandırma/komut algılandığında tanınan metin EMBER'in yerel arayüz sunucusuna iletilir. Ham ses, bu uyandırma akışında Groq'a veya başka bir bulut API'sine gönderilmez. EMBER'in yanıt üretmek için kullandığı metin tabanlı LLM isteği, yapılandırılmış sağlayıcıya gidebilir.

## İlk gerçek cihaz testi

1. `KUR.bat` ile Vosk, sounddevice ve Türkçe modelin hazır olduğundan emin ol.
2. `EMBER.bat` dosyasını aç. Mikrofon ilk açılışta kapalı görünmelidir.
3. Üst çubuktaki Mikrofon düğmesine bas; önce açılıyor, ardından yeşil "Uyandırma bekleniyor" görünmeli.
4. "Ember" de; kısa süre mavi "Komut dinleniyor" görünmeli. "Saat kaç?" gibi basit bir komut dene.
5. "Ember mikrofonu kapat" de; durum griye dönmeli.
6. `Ctrl+Alt+M` ile tekrar açıp kapatmayı dene.
7. Hoparlör düğmesinin yalnızca sesli cevapları değiştirdiğini, mikrofon durumunu etkilemediğini doğrula.

Windows mikrofon izinleri ve fiziksel aygıt bu geliştirme ortamında test edilmemiştir. Otomatik testler sahte ses aygıtları kullanır; Windows'ta gerçek mikrofon girişi için `scripts/windows/MIKROFON_TEST.bat` sonucu gereklidir.


## Sesli yanıt (hoparlör) kurulumu

Mikrofon girişi ile EMBER'in EMA Lightning sesli yanıtı iki ayrı sistemdir. Mikrofon açık olsa bile EMA Lightning kurulmadıysa EMBER'in cevabı yazılı görünür ama hoparlörden okunmaz.

- İlk kurulumda `KURULUM.bat`, EMA Lightning ve ses paketlerini de yükler.
- Paketler eksikse veya bozulduysa `KUR.bat` dosyasını çalıştır.
- Kurulumdan sonra `scripts/windows/SES_TEST.bat` ile hoparlörden “Merhaba, ben EMBER. Ses sistemim çalışıyor.” cümlesini dinle.
- Ardından `EMBER.bat` dosyasını yeniden aç. Hoparlör simgesi sesli cevapları aç/kapatır; hata durumunda tıklandığında EMA motorunu yeniden başlatmayı dener.
- İlk EMA çalıştırmasında yaklaşık 34 MB model ağırlığı Hugging Face'ten indirilir. Sonraki çalıştırmalar yerel ağırlıkları kullanır.

EMA Lightning kurulumu için Python 3.11–3.13 ve internet bağlantısı gerekir. Ses üretimi daha sonra yerel olarak CPU veya desteklenen GPU üzerinde yapılabilir.
