# EMBER ngrok erişimi — eski/legacy notu

> **P3.0 notu (26 Kasım 2026):** Bu belge tarihsel ngrok kurulumunu açıklar. Güncel `app/ember_arayuz.pyw` host doğrulaması ngrok public hostname'ini kabul etmez. Bu nedenle `NGROK_*.bat` ve `app/ngrok_*.py` çalıştırıcıları P3.0 kaynak paketinden çıkarıldı. Eski ngrok ayarlarını yeni kuruluma taşıma veya güncel Ember'e eski tünelden bağlanmayı deneme.

Yeni özel mobil erişim için `docs/MOBIL_ERISIM_KURULUM.md` ve `docs/UZAK_ERISIM_VE_MOBIL_MIMARI.md` belgelerini kullan. Güncel yol Tailscale Serve'dir; Funnel veya genel port yönlendirme kullanılmaz.

## Eski yöntemin tarihsel özeti

Eski sürümde ngrok v3, `127.0.0.1:8765` yerel HTTP sunucusunu Basic Auth katmanından geçirerek yayınlıyordu. Bunun ortak parola temelli olması nedeniyle kullanıcı/cihaz kimliği, cihaz iptali ve uygulama içi rol ayrımı sunmuyordu. Bu yöntem yeni erişim tasarımına taşınmadı.

`app/data/ngrok_ember.yml`, `app/data/ngrok_erisim.txt` ve ngrok authtoken'ı hassastır; asla kaynak paketine veya sohbete eklenmemelidir. Eski tünel/ayar kullanımı gerekiyorsa önceki sürümün arşivini ayrı ve izole ortamda değerlendir; güncel Ember ile karıştırma.
