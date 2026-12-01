# EMBER görev ve hatırlatıcı veri katmanı

`app/ember_depo.py` Python standart kütüphanesindeki `sqlite3` ile çalışır. Ayrı bir veritabanı sunucusu veya ücretli servis istemez.

## Şu anda desteklenenler

- Görev ekleme, getirme ve filtreleyerek listeleme.
- Öncelik 1 (en yüksek)–5 (en düşük), açık/sürüyor/tamamlandı/arşiv durumları.
- Son tarih, proje ve etiket kaydı.
- Hatırlatıcı ekleme, süresi gelenleri listeleme, erteleme ve gönderildi/iptal durumuna alma.
- Her değişiklik için yerel işlem geçmişi.

## Saat dilimi kuralı

Hatırlatıcı zamanı saat dilimi içermelidir. Örnek: `2026-12-01T09:00:00+03:00`. Sistem bunu UTC'ye çevirerek saklar. Saat dilimsiz `2026-12-01T09:00:00` kabul edilmez; böylece saat farkı nedeniyle yanlış zamanda hatırlatma riskini azaltır. Görev son tarihi ise yalnızca tarih olabilir (`2026-12-01`).

## Gizlilik ve güvenlik

Veri `app/data/ember_asistan.db` içinde yerel olarak saklanır. Bu dosya ve SQLite WAL yan dosyaları Git ve Graphify taramalarından hariçtir. SQL sorguları parametrelidir. Görev silme yerine arşivleme kullanılır. Hatırlatıcılar saat dilimi verilerek kaydedilir, UTC biçiminde saklanır ve süreye göre filtrelenebilir.

## Henüz yapılmayanlar

Bu modül henüz EMBER sohbetine, sesli komutlara veya otomatik bildirim zamanlayıcısına bağlanmamıştır. Kayıt oluşturur ve sorgular; kendi başına mesaj, e-posta veya bildirim göndermez. Sonraki adım, onay kontrollü araç arayüzünü eklemek ve ardından yerel zamanlayıcıyı test etmektir.
