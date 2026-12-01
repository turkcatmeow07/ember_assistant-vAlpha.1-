# EMBER — EMA Lightning ses kurulumu ve sorun giderme

## Sorunun nedeni

Önceki pakette `KURULUM.bat` yalnızca temel paketleri kuruyordu. EMA Lightning ise `requirements-voice.txt` dosyasındaydı ve ayrıca `KUR.bat` çalıştırılmadıysa EMBER yazılı cevap verir ama ses üretemezdi. EMA Lightning kaynak koddan kaldırılmadı.

## Yeni pakette

`KURULUM.bat` artık temel Python ortamı ve keyring paketinden sonra otomatik olarak `KUR.bat` dosyasını çağırır. Bu adım:

- `ema-lightning` (EMA Lightning metinden sese motoru)
- PyTorch ve EMA'nın diğer Python bağımlılıkları
- `numpy` ve `sounddevice` (ses akışını oynatmak için)
- `vosk` (yerel uyandırma/mikrofon tanıma)
- Türkçe Vosk küçük modelini

kurar. PyTorch nedeniyle kurulum indirmesi büyük olabilir. EMA'nın konuşma ağırlıkları yaklaşık 34 MB'tır ve ilk kullanımda indirilir. EMA Lightning 1.1.2 paket metadata sınıflandırıcılarında Python 3.11, 3.12 ve 3.13 listelenir; EMBER için Python 3.13 önerilir. Python 3.15, raporlanan `normalizer-tr` bağımlılığı tarafından desteklenmediği için kullanılmamalıdır. CPU'da veya desteklenen GPU'da çalışabilir.

## İlk kurulum — teknik bilgi gerektirmeyen yol

1. Python 3.13 kurulu değilse resmî 64-bit Windows yükleyicisini kur: https://www.python.org/downloads/release/python-31317/ . Python 3.15'i kaldırma.
2. EMBER açıksa tamamen kapat.
3. Proje klasöründeki güncel `KURULUM.bat` dosyasına çift tıkla. Betik Python 3.13/3.12/3.11 arar ve 3.15 ile oluşturulmuş hatalı `.venv` ortamını yeniler.
4. Kurulumun tamamlanmasını bekle.
5. `scripts/windows/SES_TEST.bat` dosyasına çift tıkla. Hoparlörden “Merhaba, ben EMBER. Ses sistemim çalışıyor.” cümlesini duyman gerekir.
5. Ses testi başarılıysa `scripts/windows/GUVENLI_GUNCELLE.bat` dosyasını çalıştır ve ardından `EMBER.bat` dosyasını aç.

## Önceden kurulmuş EMBER'i onarma

Yeni `KUR.bat` dosyası aynı ses paketlerini mevcut `.venv` ortamına kurar. EMBER'i kapat, `KUR.bat` dosyasını çalıştır, ardından `scripts/windows/SES_TEST.bat` ile hoparlörü dene ve EMBER'i yeniden aç.

## Arayüzde hoparlör düğmesi

- Normal durumda: sesli cevapları açar/kapatır.
- Ses motoru yüklenirken: geçici olarak devre dışıdır.
- Ses motoru hata verirse: düğme tıklanabilir kalır; önce kurulum yönergesi gösterilir. Paketler kurulduktan sonra düğmeye basmak EMA motorunu yeniden başlatır.

Mikrofon düğmesi ayrı sistemdir. Mikrofonu açmak EMA ses çıkışını kurmaz; hoparlör düğmesi de mikrofonu açmaz.

## Hâlâ ses yoksa

- `scripts/windows/SES_TEST.bat` penceresindeki hata metnini sakla.
- Windows Ses Ayarları'nda varsayılan çıkış aygıtını ve uygulama ses düzeyini kontrol et.
- EMBER'in `app/data/arayuz.log` dosyasının son bölümünü kontrol et. `ModuleNotFoundError` görünüyorsa `KUR.bat` başarısız olmuş veya farklı Python ortamına kurulmuş olabilir. Model indirme bağlantısı hatası görünüyorsa ilk EMA çalıştırmasının internet erişimini kontrol et.
- `scripts/windows/SES_TEST.bat` başarılı ama arayüz sessizse EMBER'i tamamen kapatıp yeniden aç.

## Python 3.15 ile ilgili tanı

`mikrofon_tani.log` içinde `C:\Python315\python.exe` görülüyorsa araç sistemdeki Python 3.15 ile çalıştırılmıştır; bu EMBER sanal ortamı değildir. Güncel `scripts/windows/MIKROFON_TEST.bat` artık bu geri dönüşü yapmaz. Ayrıntılı çözüm için `docs/PYTHON_SURUMU_DUZELTME.md` dosyasına bak.
