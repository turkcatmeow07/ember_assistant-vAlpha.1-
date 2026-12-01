# EMBER — Uzak erişim ve mobil istemci mimarisi

**Sürüm:** P3.0 mobil erişim ilk sürümü  
**Tarih:** 26 Kasım 2026  
**Durum:** Kaynak kodu ve yerel otomatik testler doğrulandı; Windows/Tailscale gerçek cihaz testi bekliyor.

## 1. Hedef ve karar

EMBER tek bir asistan ve tek bir çalışma durumu olarak kalır. Telefon için ikinci bir LLM, ayrı sohbet hafızası veya ayrı görev veritabanı oluşturulmaz. Telefon, mevcut Ember HTTP sunucusuna bağlanan mobil istemcidir.

İlk dağıtım yolu:

```text
Telefon (Android/iOS tarayıcı veya ana ekran PWA)
          │
          │ Tailscale bağlantısı; HTTPS
          ▼
Tailscale tailnet + Tailscale Serve
          │  doğrulanmış Tailscale kullanıcı başlıkları
          ▼
127.0.0.1:8765 — EMBER HTTP sunucusu
          │
          ├── Davranış motoru
          ├── Ember Core / WorldState / EventBus
          ├── Bildirim merkezi
          ├── Görev ve hatırlatıcı SQLite deposu
          └── Router → yapılandırılmış LLM sağlayıcısı
```

- Tailscale Serve yalnızca aynı tailnet içindeki cihazlara paylaşım yapar; **Funnel veya genel internete açık tünel kullanılmaz**. Kurulum mevcut başka Serve rotası veya etkin Funnel algılarsa onu ezmemek için durur.
- Python HTTP sunucusu yalnızca `127.0.0.1:8765` üzerinde dinler. LAN arayüzüne (`0.0.0.0`) bind edilmez.
- Serve'in eklediği `Tailscale-User-Login` kimliği, cihazdan gönderilen sahte aynı adlı başlıkları Serve'in silip kendi kimliğiyle değiştirmesine dayanır.
- Uygulama ayrıca yerel `remote_access.json` izin listesi ve kurulum sırasında sabitlenen tek HTTPS origin'i kontrol eder.
- Tailscale Serve kimlik başlıkları tagged cihazlarda doldurulmaz. Mobil telefon normal kullanıcı hesabıyla oturum açmış cihaz olmalıdır.

## 2. Erişim izinleri

| Yetenek | Telefon | Neden |
|---|---|---|
| Sohbet ve SSE yanıt akışı | İzinli | Ana kullanım |
| Sohbet geçmişini görme | İzinli | Aynı oturum sürekliliği |
| Görev ve hatırlatıcıları listeleme/düzenleme | İzinli | Mobil çalışma |
| Bildirimleri görme/okuma/kapatma | İzinli | Bildirim merkezini ortak kullanır |
| Bildirim tercihlerini değiştirme | İzinli | Kullanıcı kontrolü |
| API sağlayıcı yönetimi ve Combo ekranı | Engelli | Anahtar/yönlendirme yönetimi bilgisayarda kalır |
| Araç/MCP yönetimi ve yenileme | Engelli | Bilgisayar/host yetkisi |
| Bilgisayar hoparlörü TTS kontrolü | Engelli | Telefon isteği ev bilgisayarında ses çaldırmamalı |
| Bilgisayar mikrofonu/uyandırma | Engelli | Yalnızca yerel masaüstü oturumunda çalışır; `/uyan` ve `/mikrofon` uzak istemciye 403, `/nabiz` uyandırma sinyalini uzak istemciye vermez |

Uzak LLM araçları varsayılan olarak kapalıdır; yalnızca mevcut `araclar.uzaktan_izinli()` yapılandırması açıkça izin verirse çalışırlar. Mobil tarayıcı, API anahtarlarını görmez; sağlayıcı çağrısı Ember bilgisayarından yapılır.

## 3. Kimlik ve istek güvenliği

İstek kontrolleri `app/remote_access.py` ve `app/ember_arayuz.pyw` içindedir:

1. `Host` yalnızca loopback veya doğrulanmış tailnet host'u olmalı.
2. Uzak istekte Tailscale identity header bulunmalı.
3. `Tailscale-User-Login`, yerel izin listesinde bulunmalı.
4. `POST/PUT/PATCH/DELETE` isteklerinde `Origin`, kurulum sırasında `tailscale serve status` çıktısından kaydedilen tam HTTPS origin ile aynı olmalı.
5. Mutasyon yapan isteklerde `Sec-Fetch-Site: cross-site` reddedilmeli.
6. Yönetim ve host işlemleri uzak istemciden reddedilmeli.
7. Hassas HTTP cevaplarına `Cache-Control: no-store` uygulanmalı.
8. Backend sadece loopback'te dinlemeli; Tailscale kimlik başlıklarına LAN'dan doğrudan erişilebilen bir sokette güvenilmemeli.

`app/data/remote_access.json` kişisel erişim ayarıdır; `.gitignore` ile kaynak paketinin dışında tutulur. İçerdiği şey Tailscale giriş kimliği ve sabit Serve origin'idir; erişim parolası veya API anahtarı değildir.

## 4. PWA ve mobil arayüz

Dosyalar:

- `app/web/manifest.webmanifest`: uygulama adı, ana ekran modu ve ikonlar.
- `app/web/service-worker.js`: uygulama kabuğu için service worker. Özel konuşma/API cevaplarını önbelleğe almaz.
- `app/web/ember-icon-180.png`, `ember-icon-192.png`, `ember-icon-512.png`: iOS/Android ikonları.
- `app/web/arayuz.html`: mevcut sohbet istemcisi; telefon güvenli alanı, dokunma hedefleri ve uzaktan istemci görünümü.

PWA kurulabilir olması çevrimdışı sohbet anlamına gelmez. İnternet yoksa, bilgisayar kapalı/uykuda ise, Tailscale bağlanmıyorsa veya Ember sunucusu durmuşsa istemci açık bir çevrimdışı hata ekranı gösterir. Özel sohbetler servis-worker cache'ine yazılmaz. Web Push aboneliği ve uygulama kapalıyken push teslimi henüz yoktur.

Telefonun kendi mikrofonundan konuşma ve yanıtı telefon hoparlöründen dinleme bu sürümün parçası değildir. Şimdilik telefon istemcisi metin sohbeti ve görev/bildirim yönetimi sunar. Masaüstü EMA Lightning sesi telefona taşınmaz.

## 5. Çalışma ve kullanılabilirlik sınırı

İlk sürümde Ember'ın HTTP sunucusu kullanıcının Windows bilgisayarında çalışır. Tailscale Serve arka planda kalıcı yapılandırılır; Ember için Windows oturum açma başlangıç girdisi isteğe bağlı kurulur.

Telefon erişimi için bilgisayar:

- açık ve uyanık olmalı;
- Windows kullanıcı oturumu açılmış olmalı (ilk sürümde otomatik başlatma oturum açmada çalışır);
- internete bağlı olmalı;
- Tailscale bağlı olmalı;
- Ember arka plan sunucusu çalışıyor olmalı.

Bilgisayar kapanırsa, uykuya geçerse, oturum kapanırsa veya internet/Tailscale erişimi kesilirse telefon Ember'a ulaşamaz. Tailscale Serve'in `--bg` ayarı Serve yapılandırmasını Tailscale yeniden başlatmaları ve cihaz reboot'ları arasında korur; Ember Python sürecini tek başına başlatmaz. Bu nedenle ayrıca Windows başlangıç girdisi gerekir. Masaüstü bilgisayarın prizdeyken otomatik uykuya geçmesini istemiyorsan Windows **Ayarlar → Sistem → Güç ve uyku → Uyku → Prize takılıyken: Hiçbir zaman** seçeneğini elle ayarla; ekranın kapanması/Windows'un kilitlenmesi gerekmez. Bu ayar kurulum betiği tarafından değiştirilmez.

## 6. Daha büyük hedef: her yerden erişilebilir Ember

Bu P3.0 aşaması mobil istemci erişimini sağlar; gerçek 7/24 erişim sağlamaz. Uzun vadeli mimari iki çalışma alanına ayrılmalıdır:

```text
Mobil / Web / Masaüstü / gelecekte native uygulamalar
                 │
          Kimlik + istemci API'si
                 │
        Her zaman açık Ember Core
        ├── Hafıza ve görev deposu
        ├── LLM router / davranış motoru
        ├── EventBus / bildirimler
        └── cihaz ve bağlantı yöneticisi
                 │
       Güvenli cihaz ajanları / connector'lar
        ├── Windows bilgisayarı
        ├── telefon yetenekleri
        └── gelecekte ev cihazları
```

Bu hedefe geçerken:

- `app/cekirdek/`, router ve görev katmanı UI'den ayrıştırılmalı;
- HTTP API sözleşmesi web, Android ve iOS istemcilerince ortak kullanılmalı;
- kalıcı kimlik doğrulama, cihaz kaydı/iptali, oturum süresi, rate limit ve audit log eklenmeli;
- push notification altyapısı ve mobil ses oturumu eklenmeli;
- bilgisayara özgü işlemler, merkezi Core'dan ayrı bir Windows connector üzerinden yürütülmeli;
- bilgisayar erişilemezse bulut Core sohbet/hafıza görevlerini sürdürebilir; ancak bilgisayara özgü işlemi çevrimdışı host adına yapamaz.

Bu aşamada henüz VPS, bulut yedekleme, cihaz eşleştirme, push veya native mobil uygulama kurulmadı.

## 7. Gizlilik notu

Tailscale HTTPS sertifikaları için tailnet DNS adı ve cihaz adı sertifika şeffaflık kayıtlarında yayımlanabilir. Serve'i ilk kez açarken HTTPS/MagicDNS onay ekranını dikkatle oku. Gizlilik açısından cihazın görünen adını kişisel bilgi içermeyen bir adla kullanmak daha uygundur.

## 8. Test kapsamı ve doğrulanmamış alanlar

Otomatik olarak test edilenler:

- kimlik normalizasyonu ve allowlist;
- sabit origin, CSRF ve Fetch Metadata kontrolleri;
- yetkisiz kullanıcı ve yönetim rotası reddi;
- PWA manifest, service worker ve ikon HTTP rotaları;
- PWA'nın gizli API/veri cache'lemediğinin kaynak kontrolü;
- yerel dinamik loopback test portları.

Yalnızca gerçek Windows makinesinde doğrulanabilecekler:

- Tailscale Windows CLI/Serve komutları ve gerçek URL;
- HTTPS/MagicDNS onay adımları;
- Windows oturum açma başlangıç girdisi;
- Android/iOS Tailscale bağlantısı ve ana ekrana ekleme;
- mobil veri üzerinden dış ağ testi;
- PC uyku/uyanma ve yeniden başlatma davranışı.

Bu kontroller yapılmadan “telefon bağlantısı gerçek cihazda tamamlandı” denmemelidir.


**Legacy ngrok:** HTTP sunucusu artık `X-Forwarded-Host` / `X-Forwarded-Proto` başlıklarına dayanarak uzak istek kabul etmez. Eski ngrok yardımcıları ve yapılandırmaları yalnızca arşiv içindir.
