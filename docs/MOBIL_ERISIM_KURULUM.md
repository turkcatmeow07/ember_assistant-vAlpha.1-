# EMBER'i telefonda kullanma

Bu rehber, **P3.0 özel Tailscale erişimi** içindir. İlk kurulum Windows bilgisayarda yapılır.

## Gerekenler

- Windows bilgisayarda Ember kaynak paketi kurulmuş ve `KURULUM.bat` çalıştırılmış olmalı.
- `.venv\Scripts\python.exe` bulunmalı.
- Tailscale Windows uygulaması bilgisayarda kurulu ve hesaba bağlı olmalı.
- Android veya iPhone'da Tailscale uygulaması kurulmalı ve aynı Tailscale hesabıyla bağlanmalı.
- Bilgisayar açık, uyanık ve internete bağlı kalmalı. Otomatik başlangıç için Windows kullanıcı oturumu açık olmalı; ekranı kilitleyebilirsin.

## Kurulum

1. Tailscale'i hem bilgisayarda hem telefonda aç, aynı hesapla oturum aç ve bağlantının aktif olduğunu doğrula.
2. Tailscale yönetim panelinin DNS bölümünde MagicDNS ve HTTPS sertifikaları gerekirse etkinleştirilir. Serve ilk kurulumda HTTPS onayı isteyebilir.
3. Bilgisayarda `scripts/windows/UZAK_ERISIM_KUR.bat` dosyasını çift tıkla.
4. İstenirse Tailscale giriş e-posta adresini yaz. Bu adres, uygulamanın uzak erişim izin listesine kaydedilir.
5. Windows oturum açtığında Ember'ın arka planda otomatik başlaması sorusuna `E` yanıtı ver. İstemiyorsan `H` seçebilirsin; bu durumda her Windows oturumunda Ember'ı elle başlatman gerekir.
6. Kurulum sonunda konsolda yazdırılan `https://...ts.net` telefon adresini al.
7. Telefonda Tailscale bağlantısı açıkken bu adresi Chrome/Safari'de aç.
8. Tarayıcı menüsünden **Ana ekrana ekle** / **Add to Home Screen** seç. Uygulama görünümü açılır.
9. Bilgisayarın prize takılıyken uykuya geçmesini istemiyorsan Windows Ayarları → Sistem → Güç ve uyku bölümünde prize takılı uyku zaman aşımını **Hiçbir zaman** yap. Ekran kapanabilir; Windows'u kilitleyebilirsin. Ember bunu kendiliğinden değiştirmez.

## Yönetim

- `scripts/windows/UZAK_ERISIM_DURUM.bat`: Ember, Tailscale ve Serve durumunu gösterir.
- `scripts/windows/UZAK_ERISIM_DURDUR.bat`: Ember uzak erişimini, bu Serve port eşlemesini, yerel izin kaydını ve otomatik başlatma girdisini kapatır. Masaüstü GUI oturumu açıksa onu kapatmaz; yalnızca ayrı arka plan host'u durdurur.

Bu betikler tüm Tailscale yapılandırmasını veya başka Serve/Funnel servislerini sıfırlamak için tasarlanmamıştır.

## Telefonda neler var?

Metin sohbeti, mevcut sohbet geçmişi, görevler, hatırlatıcılar ve bildirim merkezi. API sağlayıcı yönetimi, Combo yönetimi, araç/MCP yönetimi ve PC hoparlörü/mikrofon işlemleri telefon erişiminde kapalıdır. Telefon mikrofonuyla konuşma ve telefondan sesli yanıt sonraki aşamadır.

## Çalışmıyorsa

1. Tailscale'in iki cihazda da bağlı olduğunu doğrula.
2. Bilgisayarın uyumadığını ve Windows oturumunun açık olduğunu kontrol et.
3. Bilgisayarda `UZAK_ERISIM_DURUM.bat` çalıştır.
4. `tailscale serve status` çıktısında telefon adresinin bulunduğunu doğrula.
5. Ember yerel sunucusu çalışmıyorsa Ember'ı yeniden başlat veya `UZAK_ERISIM_KUR.bat` çalıştır.
6. HTTPS/MagicDNS etkin değilse Tailscale yönetim panelindeki DNS/HTTPS ayarlarını kontrol et.

## Güvenlik ve erişilebilirlik sınırı

Bu yöntem genel internete açık bir web sitesi değildir. Telefon Tailscale ağına bağlı olmadan URL'yi açamaz. HTTPS sertifika adı şeffaflık kayıtlarında görünebilir; cihaz adını kişisel bilgi içermeyecek şekilde belirle. Bilgisayar kapalı, uykuda, oturumu kapalı veya internetsizse Ember'a ulaşılamaz. PWA sohbet içeriğini çevrimdışı cache'lemez. HTTPS sertifika adı şeffaflık kayıtlarında görülebileceğinden Tailscale HTTPS onayını kabul etmeden önce bunu değerlendir.
