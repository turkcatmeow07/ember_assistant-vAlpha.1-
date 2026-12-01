# Python 3.15 kurulum hatası — EMBER düzeltmesi

## Tanı raporunun gösterdiği gerçek neden

Paylaşılan raporda tanı aracı şu Python'la açılmış:

`C:\Python315\python.exe` — Python **3.15.0**

Bu, EMBER'in `.venv` ortamının oluşturulmadığını ve eski tanı betiğinin sistemdeki `python` komutuna geri düştüğünü gösteriyor. Bu nedenle `numpy` bulunamadı.

Ardından `pip`, EMA Lightning'in `normalizer-tr` bağımlılığını Python 3.15 ortamına kurmaya çalıştı. Kullanıcının raporundaki pip çıktısı, bu bağımlılığın uygun sürümünün Python 3.15'i desteklemediğini ve hiçbir dağıtımın seçilemediğini açıkça gösteriyor.

EMA Lightning 1.1.2'nin PyPI sınıflandırıcıları Python 3.11, 3.12 ve 3.13'ü listeliyor. Bu proje sürümünde EMBER için hedef Python **3.13** olarak sabitlendi.

## Yapılacak işlem

1. Python 3.13'ün 64-bit Windows yükleyicisini resmî Python sayfasından kur: https://www.python.org/downloads/release/python-31317/
2. Kurulumdan sonra Komut İstemi açıp `py -3.13 --version` komutunun `Python 3.13.x` göstermesini doğrula.
3. EMBER klasöründe yeni `KURULUM.bat` dosyasını çalıştır.
4. Yeni kurulum betiği `.venv` ortamının Python sürümünü kontrol eder. Eski ortam 3.15 ise yalnızca `.venv` klasörünü yeniden oluşturur; `data`, profil, API kasası veya Vosk modelini silmez.
5. Kurulum tamamlanınca `SES_TEST.bat`, ardından `MIKROFON_TEST.bat` çalıştır.

Python 3.15'i kaldırmak gerekmez. Python 3.13 ve 3.15 aynı bilgisayarda yan yana kurulabilir.

## Bu yamadaki davranış değişiklikleri

- `KURULUM.bat`, Python Launcher üzerinden önce 3.13, sonra 3.12, sonra 3.11 arar.
- Sadece sistemdeki Python 3.15 varsa kurulum durur ve doğru Python bağlantısını gösterir; yanlış sürümle paket yüklemez.
- `KUR.bat`, `MIKROFON_TEST.bat`, `SES_TEST.bat`, `EMBER.bat`, `UYANICI.bat` ve `GUVENLI_GUNCELLE.bat` sistem Python'una sessizce geri düşmez.
- Mikrofon tanılaması yalnızca EMBER'in `.venv` ortamında çalışır; bu sayede `C:\Python315\python.exe` gibi yanlış bir ortamdan kaynaklanan yanıltıcı `numpy` hatası engellenir.
- Cognee pilotu da 3.11–3.13 ortamını seçer ve uyumsuz eski pilot sanal ortamını yeniden oluşturur.

## Kaynaklar

- EMA Lightning PyPI metadata: https://pypi.org/project/ema-lightning/
- Python 3.13.17 Windows release: https://www.python.org/downloads/release/python-31317/
