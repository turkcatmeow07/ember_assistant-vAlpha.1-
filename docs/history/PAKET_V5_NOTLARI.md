# EMBER geliştirme paketi v5 — mikrofon tanısı, hafıza puanlaması ve görev deposu

## Bu sürümde

- Windows mikrofon girişinde aygıtın yerel örnekleme hızı önce denenir; sonra yaygın alternatif hızlar, mono/stereo ve int16/float32 biçimleri denenir.
- Aynı isimli Windows ses girişlerinde kullanıcının seçtiği host API (ör. WASAPI/MME) dikkate alınır.
- Vosk'a her zaman mono 16 kHz PCM verilir; gerçek mikrofon durumu yalnızca PortAudio akışı başarılı açıldığında etkin görünür.
- `MIKROFON_TEST.bat` cihazları ve ses seviyesini sınar; konuşmanın kendisini kaydetmez. Çıktı `data/mikrofon_tani.log` içine de yazılır.
- Cognee pilotu beş Türkçe soruda beklenen anlam parçalarını denetler; 4/5 altı başarısızdır. Pilot ana EMBER'den ayrıdır ve yalnızca örnek proje notlarını kullanır.
- Graphify kurulum betiği `uv` araç yolunu geçerli terminal oturumuna ekleyip Codex proje becerisini kurmayı dener.
- `ember_depo.py` görev, hatırlatıcı ve işlem geçmişi için SQLite veri katmanı sağlar. Henüz sohbet ve zamanlayıcıya bağlı değildir.

## Test durumu

- 181 çekirdek testi geçti.
- 41 mikrofon/uyandırıcı sunucu testi geçti.
- Toplam: **222 başarılı otomatik test**.
- Python kaynakları derleme kontrolünden, arayüz JavaScript'i Node sözdizimi kontrolünden geçti.

Bu testler sahte aygıtlar ve test verileriyle yapılır. Gerçek Windows mikrofonu ve hoparlör donanımı bu çalışma ortamında fiziksel olarak doğrulanmadı.

## Mikrofon sorunu sürerse

1. EMBER'i kapat.
2. `MIKROFON_SIFIRLA.bat` çalıştır.
3. `MIKROFON_TEST.bat` çalıştır, gerçek giriş aygıtını seç ve beş saniye boyunca konuş.
4. `data/mikrofon_tani.log` dosyasını gönder. Bu dosyada ses kaydı bulunmaz; aygıt/sürücü/format ve ses seviyesi bilgileri bulunur.
5. Tanı `[BAŞARILI]` ve sıfırdan büyük RMS veriyorsa mikrofon sesi Windows'tan geliyor demektir; sorun EMBER/Vosk uyandırma akışında aranır. Sıfırsa aygıt seçimi, Windows gizlilik izni veya giriş seviyesi incelenir.
