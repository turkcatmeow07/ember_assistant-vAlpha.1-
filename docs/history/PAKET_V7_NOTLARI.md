# EMBER v7 — Mikrofonu kapatma, ngrok güvenliği ve görev ekranı

## Bu sürümde

- Mikrofon giriş/uyandırma arayüzü kaldırıldı; ilgili HTTP uçları `410 Gone` döndürür.
- Uygulama başlangıcında mikrofon kapalı kontrolü yazılır, yeni yardımcı dinleyici başlatılmaz ve eski `ember_uyanici.py` süreçleri kapatılır.
- EMA Lightning ses çıkışı korunur.
- `ember_depo.py` SQLite katmanı `/gorevler` arayüzüne ve görev/hatırlatıcı API'lerine bağlandı.
- `/api/gorevler`, `/api/hatirlaticilar` ve ilgili POST uçları eklendi.
- Görev/hatırlatıcı uçları aynı-origin `X-Ember` UI isteği ve POST kaynak kontrolü arkasında.
- Ngrok için v3 endpoint + Traffic Policy Basic Auth yapılandırması yerel olarak oluşturulur.
- Tünel yalnızca `127.0.0.1:8765` upstream'ine gider; `Host` ngrok'ta yeniden yazılır.
- Ngrok Inspector DB, ngrok yerel web UI ve uzak agent yönetimi kapatılır.
- Dışarıdan `pagehide /kapat` isteği EMBER sunucusunu kapatamaz.
- Ngrok gizli dosyaları Windows ACL ile sadece ilgili kullanıcı ve SYSTEM'e açılır ve ZIP/Git/Graphify kapsamından hariç tutulur.
- Ngrok yapılandırması birden fazla v3 config dosyasını birleştirerek authtoken dosyasını korur; projenin endpoint listesi yalnızca bu proje için yüklenir.
- Dışarıdan GET/POST isteklerinde Host, X-Forwarded-Host, X-Forwarded-Proto ve Origin kontrolleri yapılır; POST boyutu 1 MB ile sınırlandırılır.
- `NGROK_TEST.bat`, kimlik bilgisi göndermeden dış kapının 401/403 verdiğini kontrol eder.

## Güvenlik sınırı

Basic Auth ve HTTPS tünel girişini korur; EMBER sunucusu sadece loopback'te dinler. Bu, kişisel kullanım için başlangıç korumasıdır; tünel internete açık bir adrestir. Parolayı paylaşma. Çok kullanıcılı kullanım için OAuth/OIDC ve ayrı kullanıcı yetkileri gerekir.

## Bilerek yapılmayanlar

- Ngrok'u bu geliştirme ortamından başlatmak (bu sadece kullanıcının Windows bilgisayarında yapılabilir).
- Ngrok authtoken veya LLM API anahtarı okumak/kopyalamak.
- Gerçek kişisel hafıza (Cognee) entegrasyonu.
- Hatırlatıcı zamanı geldiğinde masaüstü bildirimi veya sesli uyarı.
- Mikrofon/Vosk ses girişi.
