# EMBER mikrofon ve uyandırma

**Güncel durum:** "Ember" ya da "Hey Ember" deyince EMBER dinler. Bu özellik 26 Kasım 2026'da yeniden etkinleştirildi (v7'de kapatılmıştı). Kod ve sunucu/arayüz akışı otomatik testlerle doğrulandı; **gerçek Windows mikrofonuyla henüz denenmedi.**

## Nasıl çalışır

1. `app/ember_uyanici.py` arka planda mikrofonu dinler. Ses, bilgisayarda çalışan çevrimdışı Vosk Türkçe modeline gider.
2. Metin "Ember" / "Hey Ember" (ya da modelin benzer duyduğu "amber", "embır"...) ile başlıyorsa karar mantığı (`ad_bul.py`, `uyan_akis.py`) uyandırma sayılır. Cümle ortasında geçen "ember" ve "ambar" gibi gerçek sözcükler sayılmaz.
3. Söz tek başına söylendiyse sonraki cümle (8 saniye içinde) komut olur: "Hey Ember" ... "yarın hava nasıl".
4. Dinleyici yerel sunucuya `/uyan` sinyali yollar. Arayüz bunu yazılmış mesaj gibi gönderir; yanıt normal akışla gelir. EMBER kapalıysa açılır.
5. "Ember dur / sus / yeter" konuşan EMBER'i keser. EMBER konuşurken kendi sesini duyup tetiklenmez.
6. "Ember mikrofonu kapat" mikrofonu kapatır. Tam kapalı mikrofonu sesle açmak mümkün değildir; ekrandaki mikrofon düğmesi ya da **Ctrl+Alt+M** kullanılır. **Ctrl+Alt+E** EMBER'i uyandırır (konuşuyorsa susturur).

## Gizlilik ve güvenlik sınırı

- Ham ses kaydedilmez, diske yazılmaz, buluta gönderilmez. Yalnızca tanınan kısa metin yerel sunucuya gider.
- Komut metni, yazdığın mesajla aynı yoldan geçer (aynı LLM sağlayıcısı, aynı araç izinleri). Sesle söylemek yetkiyi artırmaz.
- Mikrofon yalnızca bu bilgisayarın yerel oturumunda çalışır. Telefon/uzak istemci `/uyan` ve `/mikrofon` uçlarına erişemez (403), `/nabiz` yanıtında uyandırma sinyalini ve mikrofon ayrıntısını görmez, mikrofon düğmesi telefonda gizlidir.
- Tarayıcı mikrofon izni hâlâ kapalıdır (`Permissions-Policy: microphone=()`): mikrofonu tarayıcı değil ayrı yardımcı süreç kullanır.
- Windows, mikrofonu kullanan uygulamayı kendi mikrofon göstergesiyle bildirir.
- İlk açılışta mikrofon **açık** gelir. Kapatma tercihin saklanır (`app/data/mikrofon_kontrol.json`). Hata olursa mikrofon kendini kapatır, tekrar tekrar denemez.
- TV/müzik "Ember..." derse tetiklenebilir; Vosk adı yanlış da duyabilir. Rahatsız ederse Ctrl+Alt+M.

## Durumlar (arayüz üst çubuğundaki mikrofon düğmesi)

| Görünüm | Anlamı |
|---|---|
| Gri, üstü çizili | Mikrofon kapalı ya da dinleyici çalışmıyor |
| Yeşil | Mikrofon akışı açık, uyandırma sözü bekleniyor |
| Mavi, yanıp söner | Uyandırıldı, komut bekleniyor |
| Turuncu | Başlıyor ya da hata (düğmenin üstüne gelince nedeni yazar) |

## Kurulum

1. `KURULUM.bat` (ya da yalnızca `KUR.bat`): `vosk`, `sounddevice`, `numpy` paketlerini ve ~35 MB Türkçe modeli (`vosk-model-small-tr-0.3`, Apache 2.0) `app\vosk_model` içine kurar. Mikrofon kurulumu başarısız olursa hoparlör çıkışı etkilenmez.
2. `EMBER.bat` ile aç. Dinleyici EMBER ile birlikte başlar ve EMBER kapanınca kapanır.
3. İsteğe bağlı: `scripts\windows\UYANICI_KUR.bat` Windows açılışında dinleyiciyi otomatik başlatır; böylece EMBER kapalıyken de "Ember" deyince açılır. Kaldırmak için `UYANICI_KALDIR.bat`.
4. Sorun varsa `scripts\windows\MIKROFON_TEST.bat` (5 saniye yalnızca ses seviyesi ölçer, kayıt tutmaz; seçilen aygıtı kaydeder). Günlük: `app\data\uyanici.log`. Sıfırlamak için `MIKROFON_SIFIRLA.bat`.

## Sınırlar

- Yalnızca Windows masaüstü. Telefon mikrofonu yoktur.
- Küçük Vosk modeli "Ember" adını her zaman doğru duymaz; yanlış pozitif/negatif olabilir. Gerçek kullanımda ölç, gerekirse `ad_bul.py` benzer-sesli biçimleri genişletilir.
- Sürekli konuşma (VAD, araya girme, yanıtı sesle bitirme) bu katmanın parçası değildir.

Eski, ayrıntılı aygıt seçimi notları: `docs/history/MIKROFON_KONTROL_ESKI_AKIS.md` (tarihsel).
