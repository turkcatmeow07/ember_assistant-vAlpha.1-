# EMBER P3.0 — Gerçek Windows/telefon kabul testi

**Amaç:** Tek Ember çekirdeğine Windows bilgisayar açıkken Android/iOS telefondan güvenli erişimi doğrulamak. Bu liste otomatik pytest'in yerine geçmez; gerçek Tailscale hesabı, Windows, tarayıcı ve telefonla yapılır.

## A. Ön koşullar

- [ ] Bilgisayarda güncel EMBER kaynak paketi açıldı.
- [ ] `KURULUM.bat` tamamlandı; `.venv\Scripts\python.exe` mevcut.
- [ ] Tailscale Windows uygulaması yüklü, aynı kullanıcı hesabıyla oturum açılmış ve bağlantı `Connected`.
- [ ] Telefonda Tailscale uygulaması yüklü, aynı kullanıcı hesabıyla oturum açılmış ve VPN bağlantısı aktif.
- [ ] Tailscale yönetim konsolunda MagicDNS ve HTTPS sertifikaları etkin. Cihaz adı kişisel bilgi içermiyor.
- [ ] Bilgisayar açık, internete bağlı ve uyku modunda değil.

## B. İlk bağlantı

1. [ ] Bilgisayarda `scripts\windows\UZAK_ERISIM_KUR.bat` çalıştırıldı.
2. [ ] İzin listesine yalnızca kullanılan Tailscale hesap e-postası yazıldı.
3. [ ] Otomatik başlangıç sorusuna tercih edilen cevap verildi. `E` seçilirse Windows oturum açma başlangıç girdisi kurulur; `H` seçilirse mevcut başlangıç girdisi kaldırılır.
4. [ ] Kurulum `KURULUM TAMAMLANDI` ile bitti.
5. [ ] Üretilen telefon adresi `https://...ts.net` biçiminde ve tailnet cihaz adıyla eşleşiyor.
6. [ ] `tailscale serve status` çıktısı Serve'in `127.0.0.1:8765` hedefine yönlendiğini gösteriyor.
7. [ ] `tailscale funnel status` kontrol edildi; EMBER kurulumu Funnel yapılandırmıyor. Bu proje için Funnel veya router port yönlendirmesi açılmadı.

## C. Telefon testi

- [ ] Telefon Tailscale VPN bağlıyken verilen HTTPS adresini açıyor.
- [ ] Sayfa Ember sohbet ekranı olarak açılıyor; sertifika uyarısı yok.
- [ ] Telefonda metin mesajı gönderildiğinde yanıt aynı bilgisayardaki Ember/LLM yapılandırmasından geliyor.
- [ ] Yenileme veya sayfayı yeniden açma sonrasında mevcut sohbet geçmişi okunabiliyor.
- [ ] Görevleri listeleme/ekleme/durum değiştirme çalışıyor.
- [ ] Hatırlatıcıları listeleme/ekleme çalışıyor.
- [ ] Bildirim merkezi listeleme, okundu işaretleme ve kapatma çalışıyor.
- [ ] Telefon ekranında PC ses, router ve masaüstü yönetim kontrolleri görünmüyor/kullanılamıyor.
- [ ] Tarayıcı menüsünden `Ana ekrana ekle` yapıldı ve uygulama görünümünde yeniden açıldı.

## D. Ağ ve uyku testi

- [ ] Bilgisayar ekranı kapalı ve Windows oturumu kilitliyken (bilgisayar uyanık kaldığı sürece) telefon erişimi sürüyor.
- [ ] Telefon Wi-Fi'dan çıkarılıp mobil veriye alınırken Tailscale VPN yeniden bağlandığında erişim sürüyor.
- [ ] Tailscale telefonda kapatıldığında URL erişimi başarısız oluyor.
- [ ] Bilgisayar uykuya alındığında erişim kesiliyor; bilgisayar uyandırılıp Tailscale bağlantısı geri geldiğinde yeniden erişim kuruluyor.
- [ ] Bilgisayar kapatıldığında erişim kesiliyor. Bu, P3.0'ın beklenen sınırıdır.

## E. Kapatma / geri alma

1. [ ] Bilgisayarda `scripts\windows\UZAK_ERISIM_DURUM.bat` çalıştırıldı; yerel sunucu ve Serve durumu gösterildi.
2. [ ] `scripts\windows\UZAK_ERISIM_DURDUR.bat` çalıştırıldı.
3. [ ] Tailscale Serve'in yalnızca EMBER port eşlemesi kaldırıldı.
4. [ ] `app/data/remote_access.json` içindeki erişim `enabled=false` durumuna geçti.
5. [ ] Windows başlangıç girdisi kaldırıldı.
6. [ ] Masaüstü GUI oturumu açıksa yerel Ember kapanmadı.
7. [ ] Telefon bağlantısı artık erişim vermiyor.

## F. Başarı ölçütü

Tüm B, C ve E maddeleri geçmeden telefon entegrasyonu kabul edilmiş sayılmaz. D bölümündeki kilitli ekran/mobil veri/uyku maddeleri de hedef kullanım koşullarında denenmelidir. Herhangi bir adım başarısızsa `UZAK_ERISIM_DURUM.bat` çıktısı ve `app/data/arayuz.log` içeriği (API anahtarı, özel konuşma veya kişisel veri paylaşmadan) incelenir.

## P3.0 sınırları

- Bilgisayar kapalı, uykuda, internetsiz veya Windows kullanıcısı oturum açmamışsa bu sürüm erişilemez.
- PWA özel konuşma ve API yanıtlarını çevrimdışı önbelleğe almaz.
- Telefon mikrofonu, telefondan TTS/sesli yanıt ve uygulama kapalıyken Web Push henüz yoktur.
- Bilgisayara özgü yönetim işlemleri uzaktan kapalıdır.
- Gerçek 7/24 erişim, daha sonra sürekli açık bir Ember Core sunucusu ve Windows connector gerektirir.
