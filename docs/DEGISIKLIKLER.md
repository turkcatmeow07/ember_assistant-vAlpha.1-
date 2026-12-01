# EMBER — Kişilik sürümü 2.0: JARVIS ruhu (27 Kasım 2026)

## Değişenler
- `app/prompts/ana_metin.txt` sıfırdan yazıldı: referans karakter (adı anılmadan) açıklanır; “efendim” hitabı, onay basamakları, itaat-itiraz dengesi, kuru mizah, bilgi sınırı dili ve inisiyatif kuralları eklendi. Özgün üslup örnekleri yenilendi.
- `app/prompts/kimlik_politikasi.txt`: esinin dürüstçe kabulü, kurgusal yetenek iddiası ve insani durum (yorgunluk/uyku) iddiası yasağı, “efendim”in yetki olmadığı maddeleri eklendi.
- `app/davranis/katmanlar/01–06` yeniden yazıldı; yeni `07_nezaket_ve_onay_dili.txt` eklendi.
- `app/davranis/motor.py`: `karsilama` modu (kısa selamlama), yedi katman, sürüm 2.0. `modlar/` içinde `karsilama.txt` eklendi; `kriz`, `durum_raporu`, `sohbet` güncellendi.
- `app/davranis/iletisim_profili.py`: `onay` alanı ve `sosyal_protokol` kaydı eklendi; hassas modda “efendim” kapalı.
- `app/ember.py`: sabit hata/limit/anahtar cümleleri bildirim diline ve “efendim” hitabına uyarlandı. `app/ember_sesli.py`, `app/web/arayuz.html`: karşılama ve bildirim metinleri “siz” kipine ve yeni sese çekildi.
- `app/kontrol.py`: “efendim” sınırı ikiye çıkarıldı (kısa yanıtta bir, uzun yanıtta en çok iki).
- `app/kullanici/profil/ad_tercihi.md`: hitap tercihi eklendi.
- `docs/KISILIK_REFERANSI.md` (yeni), `docs/JARVIS_DAVRANIS_MIMARISI.md`, `README.md`, `map.md` güncellendi.
- `tests/test_jarvis_iletisim.py`: referansın adsız açıklanması, kimlik politikası, katman 7, karşılama modu, hitap ve hata cümleleri için yeni testler.

---

# EMBER — P3.0 özel mobil erişim ve güvenlik sertleştirmesi (26 Kasım 2026)

## Eklenenler ve değişiklikler
- `app/remote_access.py`: Tailscale Serve kimlik başlıkları, tek hesap allowlist'i, sabit HTTPS origin ve istek kaynağı/Fetch Metadata kontrolleri.
- `app/uzak_erisim_yonet.py`: Tailscale durumunu fail-closed doğrulama, `tailscale serve --bg` kurulumu, durum/durdurma, arka plan host'u ve isteğe bağlı Windows başlangıç girdisi.
- Kurulum öncesi başka bir Tailscale Serve rotası veya etkin Funnel algılanırsa mevcut yayın yapılandırmasını ezmemek için durur; port 8765 başka bir servise aitse o servisi Ember diye açmaz.
- `app/ember_arayuz.pyw`: yalnızca `127.0.0.1:8765` dinleme; Tailscale kimliği + origin doğrulaması; eski `X-Forwarded-*`/ngrok kapısının reddi; uzak istemciden masaüstü yönetim ve PC mikrofon/hoparlör işlemlerinin engellenmesi.
- Telefon nabzı masaüstü pencere nabzından ayrıldı; uzaktaki `/kapat` yerel sunucuyu kapatmaz.
- `app/web/`: mobil yerleşim, PWA manifest/ikonlar ve özel API/konuşma verisini cache etmeyen service worker.
- `docs/MOBIL_ERISIM_KURULUM.md`, `docs/UZAK_ERISIM_VE_MOBIL_MIMARI.md`, `docs/P3_MOBIL_KABUL_TESTI.md`, `README.md` ve `map.md` güncellendi.
- Eski ngrok başlatıcıları yeni kaynak paketinden çıkarıldı. Sunucu yine de sahte `X-Forwarded-Host` isteklerini açıkça reddeder; eski yerel credential dosyaları pakete alınmaz.
- `KURULUM.bat` son mesajındaki güvenli güncelleme betiğinin doğru `scripts\windows\` yolu düzeltildi.

## Doğrulama
- Yerel regresyon: **281 passed, 24 skipped**.
- 24 atlama: 23 ürün kararı gereği kapalı mikrofon/uyandırma entegrasyonu; 1 isteğe bağlı MCP bağımlılığı bu ortamda kurulu değil.
- `python -m compileall -q app tests` başarılı.
- PWA manifest JSON ve 180/192/512 ikon boyutları doğrulandı.
- `app/web/arayuz.html` içindeki inline JavaScript ve `service-worker.js` için `node --check` başarılı.
- Gerçek Windows Tailscale CLI, HTTPS onay akışı, Windows başlangıç girdisi ve gerçek Android/iOS telefon bağlantısı bu ortamda çalıştırılamadı. `docs/P3_MOBIL_KABUL_TESTI.md` gerçek cihaz kabul listesidir.

## Çalışma sınırı
- P3.0'da tek Ember çekirdeği Windows bilgisayarda çalışır; telefon Tailscale Serve üzerinden aynı API'ye bağlanır.
- Bilgisayar açık/uyanık, Windows oturumu açık, internet ve Tailscale çalışır durumda olmalıdır. Ekran kilitlenebilir.
- Telefon metin sohbeti, geçmiş, görev, hatırlatıcı ve uygulama içi bildirim merkezini kullanır. Telefon mikrofonu/TTS, Web Push ve PC yönetim ekranları henüz yoktur.
- Bilgisayar kapalıyken erişim için sonraki hedef sürekli açık Core sunucusu + Windows connector'dır.

---

# EMBER — JARVIS davranış mimarisi entegrasyonu (26 Kasım 2026)

## Eklenenler
- `references/jarvis/davranis_katalogu.json`: Iron Man (2008), Iron Man 2 (2010) ve Iron Man 3 (2013) kaynaklarından 93 sahne ve 14 davranış gereksinimi; gereksinimler kanıt sahne kimliklerine bağlı.
- `references/jarvis/DAVRANIS_ANALIZI.md`: JARVIS'in konuşma ritmi, bağlamsal mizahı, bilgi sunumu, ilişki sürekliliği, risk uyarıları, muhakemesi ve kriz iletişimi analizi.
- `app/davranis/katmanlar/`: Ember'in sabit personasını değiştirmeden rol, karar, inisiyatif, risk/yetki, doğruluk ve iletişim kurallarını ayıran altı katman.
- `app/davranis/modlar/`: Sohbet, durum raporu, analiz, mühendislik, uygulama, sorun giderme, hassas ve kriz için sekiz tur modu.
- `app/davranis/motor.py`: Mesajdan davranış profili seçer ve sabit katmanlarla seçilen modu sistem istemine ekler.
- `app/ember.py` ve `app/router.py`: Davranış motoru mevcut terminal, web ve ses router akışına bağlandı; sabit `ana_metin.txt` değiştirilmedi.
- `router.SON` ve çağrı günlüğüne ham mesajı eklemeden davranış modu üst verisi eklendi.
- `docs/JARVIS_DAVRANIS_MIMARISI.md`, `map.md` ve `README.md` güncellendi.
- `app/diagnostics/uyanici_tani.py`: Windows yolunu içeren docstring raw string yapılarak Python `\u` kaçış ayrıştırma hatası giderildi; tanı mantığına dokunulmadı.

## Doğrulama
- Yeni davranış testleri: 12 başarılı.
- Tüm test paketi: **213 passed, 24 skipped**.
- 24 atlama: 1 isteğe bağlı MCP bağımlılığı, 23 ürün kararı gereği kapalı mikrofon/uyandırma entegrasyonu.
- Davranış motoru, çekirdek router ve uygulama modülleri `py_compile` ile başarılı.
- Toplu derleme kontrolünü engelleyen eski mikrofon tanı dosyasındaki Windows yolu docstring'i raw string yapıldı; işlevsel davranış değiştirilmedi.

## Sınırlar
- Bu teslimat tur bazlı davranış seçimini ve LLM istemine eklenmesini entegre eder. Sürekli sensör izleme, EventBus, gerçek proaktif bildirim, WorldState, kalıcı çok adımlı görev yöneticisi ve yeni kişisel hafıza henüz uygulanmamıştır.
- Davranış sınıflandırıcısı ilk sürümde kural tabanlıdır. `risk_sinyali` tek başına eylem yetkisi değildir; kod tarafındaki araç izinleri geçerlidir.
- Film replikleri EMBER persona metnine kopyalanmadı.

---

# EMBER, combo güncellemesi (24 Kasım 2026)

9Router tarzı 5 aşamalı planın EMBER'e uyarlanmış hâli. Plan olduğu gibi uygulanmadı: EMBER zaten
merkezi API deposu, 429 soğutması, akışlı yedekleme ve hazır sağlayıcı şablonları içeriyor.
Eklenenler, mevcut davranışı bozmadan üstüne bindi.

## Yeni
- `app/combo.py`: combo deposu (`app/data/combolar.json`), stratejiler (fallback, round_robin, weighted),
  iç içe combo, döngü ve derinlik koruması, sınıf (sohbet/kod/duygusal) bağlantısı.
- `app/router.py`: sırayı combo üretir; combo yoksa eski sıra. 5xx ve bağlantı hatasında 20 sn kısa soğutma
  (herkes soğuksa yine dener). Her model çağrısı için günlük (`router.GUNLUK`, mesaj metni yok).
- `app/ember_arayuz.pyw`: `/combolar`, `/combolar/{ekle,guncelle,sil,rota}`, `/gunluk` uçları (X-Ember zorunlu).
- `app/web/arayuz.html`: panel artık üç sekmeli: API'ler, Combo'lar, Günlük.
- Testler: `tests/test_combo.py`, `tests/test_arayuz_api.py`; `tests/test_router.py` artık birbirine bulaşmıyor.

## Kural
"Yalnızca sohbet" kapsamlı API'ler combo içinde olsa bile kod ve ağır konulara girmez.

## Bilerek yapılmayanlar
SQLite, Anthropic/Gemini'ye özel adaptörler, token sıkıştırıcı, sticky, fill_first, fusion_judge,
/v1/models ve /v1/chat/completions uçları. Gerekçeler sohbet cevabında.

## Uyandırma (24 Kasım 2026)
- `ember_uyanici.py`: çevrimdışı (Vosk) arka plan dinleyici; "Ember" duyunca EMBER'i başlatır ya da uyandırır, adın ardından gelen komutu sayfaya iletir. EMBER konuşurken tetiklenmez.
- `app/ember_arayuz.pyw`: `POST /uyan` ve `/nabiz` içinde `uyan` sinyali.
- `app/web/arayuz.html`: sunucu sinyaliyle uyanma, "/" ile yazı kutusuna geçiş, Sade hareket düğmesi, sayfa içi ses tanıma artık varsayılan kapalı (tarayıcının çevrimiçi tanıması).

## Uyandırma düzeltmeleri (devir oturumu)
- `app/uyan_akis.py`: `komut_bekle_ac()` eksikti; Ctrl+Alt+E ilk basışta hata verip kısayol dinleyicisini kapatıyordu. Eklendi.
- `ad_bul.py`: "ambarda ne var", "ambarlı" gibi ekli gerçek sözcükler artık ad sayılmıyor.
- `app/ember_arayuz.pyw`: `/uyan` artık `tur` alanını işliyor: `dur` konuşan/yanıt üreten EMBER'i keser; `kisayol` konuşuyorsa keser, değilse uyandırır;
  `ac` (ikinci başlatma) komutu ezmeden pencereyi öne getirir ya da açtırır. EMBER ikinci kez açılırsa yeni pencere açmaz.
  Pencere kapanmak üzereyken gelen uyandırma sunucuyu canlı tutar. `/nabiz` içinde `uyanici` durumu (mikrofon/model sorunu) bulunur.
  Pencereyi öne getirme (yalnızca Windows) en iyi çaba: `pencere_one_getir`.
- `app/web/arayuz.html`: sayfa `uyan` sinyalini gerçekten okuyor (komut varsa gönderir, yoksa yazı kutusuna geçer), "/" tuşu yazı kutusuna geçer,
  uyandırıcıda mikrofon/model sorunu varsa kullanıcıya düz Türkçe bildirim gösterir. (Önceki notta bunlar yazılıydı ama dosyada yoktu.)
- `ember_uyanici.py`: pencere yoksa açtırır, art arda başlatmayı 15 sn'de bire indirir, 60 sn'den eski eylemleri atar, hataları anlaşılır cümleye çevirir.
- `KUR.bat` eklendi (dokümanda anılıyordu, dosya yoktu). Windows'ta denenmedi.
- Yeni testler: `tests/test_ad_bul.py`, `tests/test_uyan_sunucu.py`, `tests/test_uyandirici_entegrasyon.py`; `tests/test_uyan_akis.py` genişletildi.

## Hata ve istem düzeltmeleri (24 Kasım 2026, oturum günlüğünden)
- `app/ember.py`: `hata_cumlesi_sec(kod, bekle)` artık 429'da "limit doldu" (süreyle, sayı yazıyla), 401/403'te anahtar sorunu söyler; eskiden her hata "bağlantıya ulaşamıyorum" diyordu.
  Yeni `teknik_ozet` ve `hata_bekleme`: ekrandaki "teknik:" satırı artık ham Groq JSON'u, kuruluş kimliği ve token sayıları yerine kısa Türkçe özet gösterir. Ham metin günlükte kalır.
- `app/ember_arayuz.pyw`, `app/ember_sesli.py`: yeni hata işlevlerini kullanır.
- `app/router.py`: istenen `max_token` sohbette 900 -> 400, duygusalda 500, kodda 1500. Groq dakikalık token sınırına istenen miktar da yazılıyor; 8000 TPM'de her mesaj ~4000 token isteyip limiti dolduruyordu.
- `ana_metin.txt`: "ARAYÜZ VE KİŞİSEL SORULAR" bölümü eklendi. Olmayan "Sohbeti dışa aktar" menüsünü uydurmayı, kimlik sorularına "Hayır, efendim" diye kestirip atmayı ve "ajanlık yapamam" cevabını düzeltir.
- Yeni test: `tests/test_hata.py`. Önceki 131 test hâlâ geçiyor (`tests/test_en2tr.py` `app/data/tr_50k.txt` olmadan çalışmaz).
- Açık iş: istem (~4200 token) 8000 TPM'lik küçük modelde hâlâ dakikada ~2 mesaja yetiyor. Kalıcı çözüm sohbet sınıfı için kısa bir istem ya da ikinci bir API.


## Mikrofon görünürlüğü ve gerçek aç/kapat kontrolü (24 Kasım 2026)
- `app/web/arayuz.html`: hoparlör/TTS düğmesinden ayrı Mikrofon durumu ve anahtarı eklendi. Kapalı, uyandırma bekliyor, komut dinleniyor, başlatılıyor ve hata halleri görsel olarak ayrılıyor.
- `app/ember_arayuz.pyw`: `/mikrofon` uç noktası, atomik mikrofon kontrol dosyası ve yardımcı süreç başlatma eklendi. `/nabiz` gerçek mikrofon durumunu döndürüyor.
- `ember_uyanici.py`: mikrofon devre dışı bırakıldığında Vosk giriş akışı kapanıyor; Ctrl+Alt+M mikrofonu açıp kapatıyor. Ctrl+Alt+E mevcut uyandırma kısayolu olarak kaldı.
- `app/uyan_akis.py`: “Ember mikrofonu kapat” ve “Ember mikrofonu aç” komutları normal sohbet mesajı yerine mikrofon eylemi olarak tanınıyor.
- Tam kapalı mikrofonu sesle açmak mümkün olmadığından arayüz düğmesi ve Ctrl+Alt+M alternatifleri sunuluyor.
- `mikrofon_kontrol.json` operasyonel dosyası Graphify ve Git taramalarından hariç tutuldu.
- Testler: **187 passed**. UI JavaScript'i Node.js sözdizimi kontrolünden geçti. Windows mikrofon aygıtı testi kullanıcı bilgisayarında yapılmalı.
- `scripts/windows/GRAPHIFY_KUR.bat` eklendi; güncel resmi `graphifyy` paketi ve Codex proje becerisi için. Graphify henüz bu ortama kurulmuş veya grafik üretilmiş değil.


## Cognee kişisel hafıza pilotu (24 Kasım 2026)
- `app/hafiza_pilot/cognee_turkce_pilot.py`: kişisel profil veya sohbet geçmişi okumayan, yalnızca örnek EMBER proje notlarıyla Türkçe hatırlama sorguları yapan pilot eklendi.
- `scripts/windows/HAFIZA_PILOT_KUR.bat`: Cognee ve GLiNER'i ana EMBER `.venv` ortamından ayrı `.venv-hafiza` içine kurar.
- Cognee sistem/veri depoları ve model önbelleği `app/hafiza_pilot/veri/` altında tutulur; bu klasör Git ve Graphify taramalarından hariçtir.
- Pilot LLM API anahtarlarını boşaltır, `gliner_demo` çıkarıcısı ve yerel embedding ile deneme yapar; ana uygulamaya bağlanmaz.
- Cognee'nin GLiNER yerel entegrasyonu resmî kaynakta demo olarak nitelendirildiğinden Türkçe doğruluğu yeterli görülmeden üretim hafızası yapılmayacak.

## 2026-11-24 — EMA Lightning ses sorunu düzeltmesi

- Sorunun nedeni: `KURULUM.bat` yalnızca `requirements.txt` kuruyordu; EMA Lightning yalnızca `requirements-voice.txt` içindeydi ve kullanıcıya ana kurulumdan sonra `KUR.bat` çalıştırması açıkça söylenmemişti.
- `KURULUM.bat` artık temel kurulumdan sonra `KUR.bat` dosyasını otomatik çağırıyor. Böylece EMA Lightning, PyTorch bağımlılığı, `sounddevice`, Vosk ve Türkçe Vosk modeli standart kurulumun parçası.
- `scripts/windows/SES_TEST.bat` eklendi. Bu, GUI'den bağımsız olarak EMA Lightning ile örnek Türkçe cümle çalıp hoparlörü sınar.
- GUI hata durumunda hoparlör düğmesini devre dışı bırakmıyor. Eksik kurulum uyarısı gösteriyor; kurulum tamamlandıktan sonra düğme EMA motorunu yeniden başlatabiliyor.
- `/ses/yenile` endpoint'i eklendi; eşzamanlı birden fazla EMA başlatılmasını önleyen kilit korundu.
- `/ses` endpoint'i ses motoru hazır değilken hatalı biçimde `ses_acik` durumunu değiştirmiyor; HTTP 409 ve anlaşılır yönerge döndürüyor.
- Otomatik testler: 190 başarılı. Gerçek hoparlör/Windows aygıtı ve ilk model indirme bu çalışma ortamında fiziksel olarak test edilemedi.
- Yeni temiz ZIP kişisel `profil.txt` ve API anahtar ayarlarını içermez. `profil.txt` bulunmadığında uygulama artık boş kişisel profil ile açılır; kullanıcı kendi profilini ayrıca ekleyebilir.


## Mikrofon uyumluluğu — 24 Kasım 2026

- Sabit 16 kHz mono/int16 giriş varsayımı kaldırıldı. Windows aygıtları 16/22.05/32/44.1/48 kHz, mono/stereo, int16/float32 seçenekleriyle deneniyor.
- Stereo giriş mono'ya; float32/int16 giriş Vosk'un beklediği int16 mono 16 kHz akışına dönüştürülüyor.
- Tanılama aracı gerçek giriş aygıtlarını listeliyor, 5 saniye ses düzeyi ölçüyor, ses kaydı saklamıyor ve başarılı aygıt/host API seçimini yerel ayar dosyasına kaydediyor.
- UI durumuna gerçek kanal sayısı ve ses biçimi bilgisi eklendi.
- Otomatik test paketi: 203 başarılı test. Gerçek Windows mikrofon testi kullanıcı cihazında bekliyor.


## Mikrofon sürücü uyumluluğu ve hafıza pilotu — 24 Kasım 2026

- Mikrofon seçimi kaydedilmiş Windows host API adına göre de eşleştirilir; aynı isimle görünen MME/WASAPI gibi çoğaltılmış girişler ayrıştırılır.
- Giriş akışı için 16/22.05/32/44.1/48 kHz, mono/stereo ve int16/float32 seçenekleri denenir; Vosk tarafına mono 16 kHz PCM verilir. Aktif durumu yalnızca gerçek PortAudio akışı başladıktan sonra gösterilir.
- `scripts/windows/MIKROFON_TEST.bat` gerçek Windows cihazında çalıştırılmalıdır; otomatik sahte aygıt testleri donanımın çalıştığını kanıtlamaz.
- Graphify kurulum betiği uv araç dizinini geçerli PATH listesine ekleyerek kurulum sonrası komut bulunamaması riskini azalttı.
- Cognee pilotuna içerik doğruluğu puanlaması eklendi: 5 Türkçe sorudan en az 4 doğru eşleşme bekleniyor; alakasız sonuç artık başarı sayılmıyor. `summary_method="from_extraction"` seçilerek GLiNER çıkarımından özetleme yapılıyor.
- Testler: **222 passed**; Python derleme ve arayüz JavaScript kontrolü başarılı. Gerçek Windows mikrofonu, Graphify kurulumu ve Cognee model indirmesi bu ortamda doğrulanamadı.


## Görev ve hatırlatıcı veri temeli — 24 Kasım 2026

- `app/ember_depo.py` eklendi: görev, hatırlatıcı ve denetim kaydı tablolarını yerel SQLite içinde oluşturur.
- Görevlerde öncelik (1-5), durum, son tarih, proje ve etiket alanları bulunur; silme yerine arşivleme desteklenir.
- Hatırlatıcılar açık saat dilimi ister ve UTC'ye normalize edilir; süresi gelen kayıtlar listelenebilir, ertelenebilir veya gönderildi olarak işaretlenebilir.
- Tüm sorgular parametrelidir; işlem geçmişi görev/hatırlatıcı değişikliklerini kaydeder.
- Veritabanı dosyası `app/data/ember_asistan.db` ve WAL yan dosyaları Git/Graphify kapsamı dışında tutulur.
- Bu ilk sürüm sohbet arayüzüne veya otomatik zamanlayıcıya bağlı değildir; sadece güvenli veri katmanıdır.
- Cognee pilotu 5 soruda doğru anlam parçalarını denetleyecek şekilde geliştirildi; en az 4/5 başarı şartı var.
- Graphify kurulum betiği `uv` araç dizinini geçerli komut oturumunun PATH'ine ekler.
- Testler: **217 passed**; Python derleme ve arayüz JavaScript sözdizimi kontrolü başarılı.


## v6 — Python 3.15 uyumluluk hatasının düzeltilmesi

- Kullanıcının tanı raporu, mikrofon testinin `C:\Python315\python.exe` ile çalıştığını ve `normalizer-tr` paketinin Python 3.15 için uygun sürüm sunmadığını gösterdi.
- `KURULUM.bat` artık Python Launcher üzerinden 3.13 → 3.12 → 3.11 arar; sadece Python 3.15 varsa ses paketlerini yanlış ortama kurmadan durur.
- Var olan `.venv` Python 3.15 ise yalnızca bu sanal ortamı yeniden oluşturur; kullanıcı verilerine dokunmaz.
- Mikrofon, ses testi, uygulama başlatma, uyandırıcı ve keyring betikleri sistem Python'una geri düşmeyecek şekilde sertleştirildi.
- Cognee pilotu da desteklenen 3.11–3.13 sürümlerini seçer.
- Tanı raporundaki asıl hata ve kullanıcı adımları `docs/PYTHON_SURUMU_DUZELTME.md` içine yazıldı.

## v6 — Python 3.15 tanı raporuna göre kurulum düzeltmesi

- Kullanıcının raporu, mikrofon testinin sistemdeki `C:\Python315\python.exe` üzerinden çalıştırıldığını ortaya çıkardı. Önceki `scripts/windows/MIKROFON_TEST.bat` sanal ortam yoksa sistem Python'una geri düşüyordu; bu davranış kaldırıldı.
- EMA Lightning 1.1.2 için proje Python 3.13'ü önerir; 3.11 ve 3.12 de kurulum betiğinin desteklediği sürümlerdir.
- `KURULUM.bat` önce `py -3.13`, sonra `py -3.12`, sonra `py -3.11` arar. Python 3.15'i kaldırmayı istemez.
- Uyumlu olmayan `.venv` yalnızca kurulum sırasında yeniden oluşturulur; kullanıcı verisi klasörlerine dokunulmaz.
- Ses, mikrofon, uygulama başlatma, uyandırıcı ve keyring betikleri artık sistem Python'una sessiz geri dönüş yapmaz.
- Cognee pilotunun Python seçimi de 3.11–3.13 olarak netleştirildi.
- Yeni testler: 6 Python/Windows başlatma güvenliği testi.
- Doğrulama: 205 test (entegrasyon dosyası hariç) ve ayrıca 23 uyandırıcı entegrasyon testi geçti; toplam 228 test. `py_compile` başarılı. Windows üzerinde `.bat` çalıştırması ve gerçek ses aygıtı doğrulaması bu ortamda yapılamadı.


## v7 — Mikrofon devre dışı, güvenli ngrok ve görev ekranı

- Mikrofon/uyandırma zinciri arayüzden ve HTTP API'den devre dışı bırakıldı; EMA Lightning hoparlör çıkışı korundu.
- Eski uyandırıcı yardımcı süreci yalnızca tam `ember_uyanici.py` komut satırı eşleşmesiyle kapatılır; yeni süreç başlatılmaz.
- `app/ember_depo.py` yerel SQLite görev/hatırlatıcı katmanı `/gorevler` sayfasına bağlandı.
- Görev ve hatırlatıcı ekleme, listeleme, durum güncelleme ve arşiv/iptal uçları eklendi. Hatırlatıcı bildirimi henüz gönderilmez.
- Ngrok v3 endpoint + Basic Auth Traffic Policy, Host header rewrite, Inspector DB kapatma, Agent web UI kapatma ve loopback upstream hazırlandı.
- Ngrok Basic Auth parolası yerel oluşturulur, Windows ACL ile korunur ve paylaşılabilir ZIP'lere girmez.
- POST kaynak/Origin doğrulaması, güvenlik yanıt başlıkları ve uzak sekme kapatmanın yerel sunucuyu kapatmaması eklendi.


## v7 — Mikrofonu durdurma, güvenli ngrok ve görev ekranı (25.11.2026)

- Mikrofon ve uyandırıcı üründen geçici olarak çıkarıldı; EMA Lightning TTS korunuyor.
- Yerel sunucu sadece `127.0.0.1:8765` arayüzünde kalır.
- Ngrok Agent Config v3 + Basic Auth + Host rewrite ile HTTPS tüneli hazırlandı.
- Ngrok Inspector veri tabanı ve yerel 4040 web arayüzü kapalı; uzak agent yönetimi kapalı.
- GET/POST Host/forwarded header/Origin doğrulaması, CSP ve güvenlik başlıkları, 1 MB POST sınırı eklendi.
- Gizli Basic Auth parolası yerelde rastgele üretilir; Windows ACL uygulanır. Authtoken okunmaz veya projeye taşınmaz.
- `/gorevler` ekranı ve SQLite görev/hatırlatıcı uçları eklendi. Hatırlatıcılar şu an kayıttır; bildirim motoru sonraki aşamadır.
- `scripts/windows/NGROK_TEST.bat` kimlik bilgisi göndermeden dış giriş kapısının açık olmadığını doğrular.
- Otomatik test: 201 başarılı; 23 eski mikrofon/uyandırıcı entegrasyon testi bilerek atlandı. JavaScript ve Python derleme kontrolleri geçti; ngrok hesabı/domain gerçek Windows oturumu burada çalıştırılamadı.


## v9 — Ngrok CLI ve config yolu algılama düzeltmesi (25.11.2026)

- Kullanıcının `ngrok config check` komutu geçerli dosyayı bulduğu hâlde v7/v8 BAT betiğinin `%LOCALAPPDATA%\ngrok\ngrok.yml` kontrolünde hata vermesi üzerine sabit dosya yolu kontrolü kaldırıldı.
- `ngrok_tunel_baslat.py` eklendi: `shutil.which("ngrok")` ile Windows PATH'teki gerçek CLI yolunu bulur; `ngrok config check` çıktısından ngrok'un kullandığı varsayılan YAML yolunu okur.
- Varsayılan ve EMBER'e ait yapılandırma dosyaları `ngrok config check --config` ile birlikte doğrulanır; ardından `ngrok start --config ... ember` doğrudan çağrılır.
- Token, parola veya YAML dosyası içeriği terminale yazdırılmaz.
- `scripts/windows/NGROK_BASLAT.bat` artık `%LOCALAPPDATA%` yolunu sabit varsaymaz; eski/yeni Windows kurulum konumlarına ve WindowsApps CLI alias'ına uyumlu çalışır.
- Yapılandırma yolu ngrok çıktısıyla Python dosya sistemi görünümü arasında hâlâ uyuşmazsa `LOCALAPPDATA`, `USERPROFILE` ve `dir` tanı komutlarını verir.
- Testler: config check çıktısından Windows yolunu okuma, tırnaklı yol ve eksik yol hatası için 3 otomatik test. Windows bilgisayarında gerçek ngrok oturumu ayrıca doğrulanmalıdır.


## Ember Core P2 ilk entegrasyonu — 26 Kasım 2026

- `app/cekirdek/world_state.py` eklendi: JSON uyumlu `StateFact` kayıtları; kaynak, UTC gözlem zamanı, isteğe bağlı TTL, güven seviyesi, hassasiyet ve prompt görünürlüğü taşır. TTL'si dolan kayıtlar temizlenir.
- `app/cekirdek/event_bus.py` eklendi: süreç içi EventBus, tam/prefix wildcard abonelik, son 200 olaylık RAM geçmişi ve handler hata izolasyonu. Handler'lar senkron ve kısa çalışmalıdır.
- `app/cekirdek/context.py` eklendi: her LLM turu için `CoreContext` ve sınırlı dünya modeli görüntüsü oluşturur.
- `app/cekirdek/runtime.py` eklendi: merkezi `EmberCore` / `CORE`; tur başlangıç-bitiş ve sağlayıcı sonuçlarını dünya modeli durumuna bağlar. `CORE.set_fact()` / `remove_fact()` durum değişikliği olaylarını yayınlar; olay payload'ına olgu değeri koymaz.
- `app/ember.py`: `sistem_metni()` CoreContext'i opsiyonel parametreyle alır. Yalnızca `trusted + public + prompt_visible=True` olgular LLM istemine eklenir. Varsayılan kayıtlar prompt dışında kalır.
- `app/router.py`: her `akis_denetimli()` çağrısı için tur başlangıç/bitiş olayı; sağlayıcı başarı/başarısızlık olayı yayınlanır. Ham kullanıcı mesajı/cevabı olay geçmişine yazılmaz. Generator iptali `cancelled` olarak raporlanır.
- Testler: **225 passed, 24 skipped**. 12 yeni Core testi eklendi; 1 MCP bağımlılığı ve 23 ürün kararıyla kapalı mikrofon/uyandırıcı testi atlandı.
- Henüz yapılmadı: Windows CPU/RAM/disk/pil sensörleri, periyodik izleme, bildirim politikası, olay kalıcılığı, TaskManager ve PolicyEngine.
- Ayrıntılı veri sözleşmeleri ve sınırlar: `docs/EMBER_CORE_MIMARISI.md`; ana harita: `map.md`.


## Ember Core sağlamlaştırma ve regresyon doğrulaması — 26 Kasım 2026

- `WorldState.set_fact()` içinde `prompt_visible` alanı için katı bool doğrulaması eklendi; `"false"` gibi metinler yanlışlıkla izin olarak yorumlanmaz.
- TTL doğrulaması sonlu ve pozitif sayıyla sınırlandı; `NaN`, sonsuz ve bool değerleri reddedilir. `observed_at` için timezone bilgili `datetime` zorunludur.
- EventBus olay kopyalarını abonelere ve geçmiş okuyucularına ayrı ayrı verir; dışarıdan payload değiştirilmesi saklanan olay geçmişini değiştirmez.
- Tam test: **227 passed, 24 skipped**. Atlananlar: 1 isteğe bağlı MCP bağımlılığı (kurulu değil), 23 mikrofon/uyandırıcı entegrasyon testi (ürün kararı gereği devre dışı).
- `python -m compileall -q app tests`: başarılı. Gerçek Windows telemetrisi, mikrofon ve dış servisler bu derleme/test sonucu ile doğrulanmış değildir.


## P2.1 — Windows telemetri, eşik motoru ve kalıcı sistem olayları (26 Kasım 2026)

- `app/cekirdek/windows_telemetry.py`: Harici bağımlılık kullanmadan Win32 `GetSystemTimes`, `GlobalMemoryStatusEx`, sistem diski ölçümü ve `GetSystemPowerStatus` üzerinden CPU/RAM/disk/pil verisi alır. Diğer işletim sistemlerinde açıkça `unsupported` döner. CPU ilk sayaç ölçümünde yüzde vermeyebilir.
- `app/cekirdek/telemetry_service.py`: GUI açılışında Windows için 30 saniyelik düşük frekanslı daemon worker başlatılır; veriler `WorldState` içine güvenilir/kamusal ve TTL'li dört özet olgu olarak aktarılır. Kapanışta worker durdurulur.
- `app/cekirdek/thresholds.py`: CPU ≥90% üç ardışık örnek, RAM ≥90% iki örnek; disk boş alanı ≤10% veya ≤5 GB; pil deşarj olurken ≤20% için alarm üretir. Kritik eşikler disk ≤5%/≤2 GB, pil ≤10%, RAM ≥97%; histerezis alarmın titremesini önler.
- `app/cekirdek/event_store.py`: yalnızca `system.alert.*`, `system.sensor.failed` ve `system.telemetry.unsupported` olaylarının izinli üst veri alanlarını `app/data/ember_core.db` içine yazar. Retention 30 gün, üst sınır 1000 olay. Ham konuşma, LLM cevabı, API anahtarı veya dosya yolu kaydedilmez.
- `app/cekirdek/runtime.py`, `app/cekirdek/__init__.py`, `app/ember_arayuz.pyw`: Core yaşam döngüsü ve Windows başlangıç/kapanış entegrasyonu eklendi.
- `app/diagnostics/telemetri_test.py` ve `scripts/windows/TELEMETRI_TEST.bat`: hedef Windows cihazında Win32 API ölçümlerini sınamak için eklendi.
- Testler: **240 passed, 24 skipped**; 13 P2.1 testi eklendi. `python -m compileall -q app tests` başarılı. 1 opsiyonel MCP ve 23 kapalı mikrofon/uyandırma testi atlandı.
- Sınır: Bu çalışma ortamı Windows olmadığı için Win32 çağrıları gerçek donanımda doğrulanmadı. P2.1 yalnızca ölçüm ve olay kaydı üretir; toast bildirimi, sessiz saat politikası veya otomatik düzeltme yapmaz.


## P2.2 — Bildirim politikası ve dikkat yönetimi (26 Kasım 2026)
- `app/cekirdek/notification_policy.py`: yalnızca allowlist sistem olayları için sabit Türkçe başlık/mesaj üretir; warning/critical önceliği, local-time sessiz saat hesabı ve ayar doğrulamasını uygular.
- `app/cekirdek/notification_center.py`: SQLite bildirim kutusu; alarm anahtarı başına tek aktif kayıt, warning→critical yükseltme, sensör hata cooldown'u, çözülme, okunma/kapatılma ve geçmiş sınırı.
- `app/cekirdek/runtime.py`: `start_notifications`, liste/ayar/read/dismiss API yöntemleri ve kapanış yaşam döngüsü. Bildirim ve EventStore aynı `ember_core.db` içinde ayrı tablolar kullanır.
- `app/ember_arayuz.pyw`: korumalı `GET /api/notifications` ve `POST /api/notifications/{read,dismiss,settings}` uçları.
- `app/web/panel.html`: `#bildirimler` sekmesi, sayaç, sessiz saat/iyileşme tercihleri ve bildirim kutusu. Dört saniyelik panel yenileme düzeni kullanılır.
- Kritik alarmlar sessiz saati aşar. Normal olaylar sessiz saat bitimine ertelenir; ertelenenler badge unread sayısına dahil edilmez.
- Windows Action Center toast, sesli bildirim, görev/hatırlatıcı zamanlayıcısı bağlantısı ve otomatik düzeltici eylem bu fazda yoktur.
- Testler: `tests/test_notifications.py` + `tests/test_arayuz_api.py`; ilk tam regresyon `254 passed, 24 skipped` (sonraki üç sınır testi eklenmeden önce). Panel JavaScript'i `node --check` ile söz dizimi kontrolünden geçti.


### P2.2 son regresyon ve dağıtım paketi doğrulaması — 26 Kasım 2026

- Tam regresyon son hâliyle yeniden çalıştırıldı: **257 passed, 24 skipped**. Atlanan testlerin nedeni değişmedi: 1 isteğe bağlı MCP bağımlılığı ve ürün kararıyla devre dışı bırakılan 23 mikrofon/uyandırıcı testi.
- `python -m compileall -q app tests` başarılı. `app/web/panel.html` içindeki JavaScript `node --check` ile doğrulandı.
- `map.md`, `README.md` ve `docs/EMBER_CORE_MIMARISI.md` P2.2 kaynakları, dosya konumları ve test sonucu ile eşitlendi.
- Dağıtım paketi kişisel SQLite veritabanı, arayüz günlüğü, geçici hata durumu, API/kişisel profil ve ngrok erişim bilgileri olmadan hazırlanır.
- Gerçek Windows Action Center bildirimi ve fiziksel Win32 telemetri testi bu çalışma ortamında doğrulanmadı.


## 26 Kasım 2026 — P3.0: Özel mobil erişim / PWA

- Tek Ember sunucusuna Tailscale Serve arkasından güvenli mobil web erişimi eklendi.
- Backend loopback üzerinde kalır; Tailscale kullanıcı kimliği allowlist ve sabit HTTPS origin ile doğrulanır.
- Telefon görünümünde masaüstü router/hoparlör kontrolleri gizlenir; host TTS uzaktan isteklerde çalıştırılmaz.
- PWA manifest, Android/iOS ikonları ve çevrimdışı bağlantı hata ekranı eklendi; özel API/sohbet verisi cache edilmez.
- Windows kurulum/durum/durdurma betikleri ve mobil kurulum/mimari belgeleri eklendi.
- Yerel otomatik testler kaynak kodu ve HTTP rotalarını doğrular; gerçek Tailscale/Windows/telefon testi kullanıcı makinesinde bekliyor.


## P4 — Persona, kullanıcı profili, yetenek kaydı ve bağımlılık haritası (26 Kasım 2026)

- `app/prompts/ana_metin.txt` yalnızca Ember'ın karakter kimliği, mizacı, mizahı ve sabit konuşma sesini taşıyacak şekilde sadeleştirildi. Kullanıcıya özgü iletişim tercihi profil dosyasına taşındı.
- `app/prompts/builder.py` ve `app/prompts/__init__.py` eklendi. Sistem istemi artık persona, güvenlik politikası, ilgili kullanıcı profili, davranış, gerçek kanal, yetenek kaydı, CoreContext ve saat bağlamını tek yerde birleştirir. `app/ember.py` geriye uyumlu ince sarmalayıcı olarak kaldı.
- `app/cekirdek/zaman.py` eklendi; Türkçe sayı/saat biçimi ve bilgisayar saati bağlamı prompt oluşturucudan ayrı bir sorumluluğa taşındı.
- `app/config/yetenekler.json` yetenek kataloğudur; `app/cekirdek/yetenek_kaydi.py` yalnızca izinli denetleyicilerle çalışma anı durumunu hesaplar. Manifest modül import etmez, komut çalıştırmaz ve izin oluşturmaz.
- `app/kullanici/` altında kullanıcı profil belgeleri konu ve görünürlük kuralına göre ayrıldı: ad tercihi, iletişim tercihleri, hedefler, çalışma biçimi, dönemsel durum, kimlik ayrıntıları ve hassas sınırlar. Orijinal profil içeriği korundu; dosyalar ayrı ayrı seçilir.
- `ProfilYoneticisi` belge yolu güvenliğini, manifest doğrulamasını, eksik dosya sağlık kontrolünü ve prompt'a seçici eklemeyi yönetir. Hassas dosyalar yalnızca kullanıcı konuyu açtığında yüklenir.
- `app/prompts/guvenlik_politikasi.txt` güvenlik politikası; `app/prompts/kanallar/sesli.txt` yalnızca gerçek TTS kanalında kullanılan biçim politikasıdır.
- `app/araclar/dongu.py` içindeki sabit sesli çıktı varsayımı kaldırıldı; araç ekinde etkin kanal politikasına yönlendirme kullanılır.
- `map.md` sürüm 3.0'a yükseltildi: bağlayıcı mimari kuralları, veri/bağımlılık akışı, dosya sorumlulukları, çağıranlar, girdiler/çıktılar ve “yapmaması gereken” sınırları eklendi.
- Genel paylaşım ile kullanıcıya özel kişisel ZIP ayrıldı. Profil belgeleri bu özel arşive dahil edilebilir; `.gitignore` ile genel Git paylaşımından çıkarılmaya devam eder. API anahtarı, veritabanı, log, `.env`, uzak erişim yapılandırması ve diğer cihaz sırları dışarıda kalır.
- Testler: **290 passed, 24 skipped**. Atlananlar: 1 isteğe bağlı MCP bağımlılığı ve 23 devre dışı mikrofon/uyandırıcı entegrasyon testi.


## P4.1 — Bağlayıcı mimari haritası ve regresyon eşleştirmesi (26 Kasım 2026)

- `map.md` sürüm 3.1'e yükseltildi. Üretim bileşeni kayıtlarında sorumluluk, girdi/kaynak, çağıran, çıktı/tüketen, yan etki/kalıcılık, test karşılığı ve yapmaması gereken sınırı tanımlandı.
- `map.md` içine `tests/` altındaki 23 test dosyasının tamamını ve doğruladığı bileşenleri gösteren test envanteri eklendi. `tests/test_architecture_map.py` haritada tüm test dosyalarının bulunmasını zorunlu kılar.
- Bağlayıcı kural netleştirildi: tek sorumluluk, fonksiyon başına dosya açmak demek değildir; farklı değişim nedeni, güven sınırı veya yaşam döngüsü olan bileşenler ayrılır, birlikte değişen küçük yardımcılar aynı modülde kalabilir.
- `README.md` ve `map.md` ilk P4.1 regresyonunda **297 passed, 24 skipped** olarak güncellendi; yeni denetim testi eklendikten sonra ikisi de **300 passed, 24 skipped** değerine tekrar eşitlendi.
- Atlananlar: 1 isteğe bağlı MCP bağımlılığı bulunmadığı için; 23 mikrofon/uyandırıcı entegrasyon testi ürün kararıyla devre dışı. Bu sonuç gerçek Windows/Tailscale/telefon uçtan uca testini kapsamaz.

- Yetenek denetimi sertleştirildi: LLM sağlayıcı anahtarı/yapılandırması bulunması artık canlı ağ/API bağlantısı kanıtı sayılmaz; durum `configured_unverified` olarak raporlanır. WorldState yeteneği dosya varlığı yanında gerçek `CORE` nesnesi ve gerekli arayüzlerle doğrulanır.
- Bu ek denetimler sonrası tam regresyon: **300 passed, 24 skipped**.

- Yetenek kataloğundaki her girdinin `YetenekKaydi` içinde tanımlı bir denetleyiciye bağlı olduğunu doğrulayan test eklendi; özel kullanıcı profilinin hem Git hem Graphify indekslerinden çıkarıldığı ayrıca test ediliyor.
- Nihai regresyon ve paket öncesi kaynak doğrulaması: **302 passed, 24 skipped**; `compileall` ve JSON sözdizimi kontrolleri başarılı.

- Persona sınırı daha da sıkılaştırıldı: insan/AI temsili ve gerçek insan deneyimi iddiasına ilişkin maddeler `ana_metin.txt` ve davranış rol katmanından çıkarılarak tek sahibi olan `app/prompts/kimlik_politikasi.txt` dosyasına taşındı. `PromptBuilder` bu politikayı ayrı ve zorunlu kaynak olarak birleştirir.
- Nihai mimari regresyonu (kimlik politikası ayrımı dahil): test sayısı aşağıda son paket testinde raporlanır.

- İsim açılımı ve kendini tanıtma kuralı da persona dosyasından çıkarıldı; `kimlik_politikasi.txt` bu bilgi ve dürüst temsil kurallarının tek sahibi oldu. `ana_metin.txt` artık yalnızca Ember'ın mizacı, mizahı, kişiliği ve konuşma sesini taşır.


## P4.2 — Persona sınırının kesinleştirilmesi ve kaynak politikası (26 Kasım 2026)

- `app/prompts/ana_metin.txt` içinden isim açılımı, kendini tanıtma ve insan/AI temsiline ilişkin kurallar çıkarıldı. Dosyada yalnızca Ember'ın kişiliği, mizacı, mizahı ve konuşma sesi kaldı.
- Bu kimlik/temsil kuralları `app/prompts/kimlik_politikasi.txt` dosyasına taşındı. `PromptBuilder` hem kimlik hem güvenlik politikasını zorunlu kaynak olarak okur; biri eksikse eksik sistem talimatıyla model çağrısı yapılmaz.
- `map.md` sürüm 3.2'ye yükseltildi. `kimlik_politikasi.txt`, paket API dışa aktarımları, test eşleştirmesi ve kişisel paket sınırı haritada gösterildi.
- `.graphifyignore` içine `app/kullanici/profil/*.md` eklendi; kişisel profil Graphify indeksine de girmez.
- Profil içeren kişisel çalışma paketi genel paylaşım paketinden ayrıldı; paket politikası `docs/PAKET_GIZLILIK.md` içinde.
- Yeni fail-closed prompt ve kimlik politikası testleriyle tam regresyon: **304 passed, 24 skipped**.


## 26 Kasım 2026 — P4.3 JARVIS davranış analizi entegrasyonu

- Kullanıcının sağladığı üç filmden 93 seçilmiş sahne üzerine hazırlanan tam derin analiz `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md` konumuna alındı.
- Analizden çıkarılan 28 davranış gereksinimi `references/jarvis/gereksinimler.json` içinde tekil kimlik, kaynak örneği, gerçek modül bağlantısı, uygulama durumu ve açık boşlukla kaydedildi.
- `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md` insan tarafından okunabilir izlenebilirlik tablosu olarak eklendi.
- `app/davranis/iletisim_profili.py` eklendi. Aynı Ember personası içinde sosyal/doğal, operasyonel, telemetri, analitik, risk/itiraz ve kriz iletişim kaydını seçer; bilgi sırası, ayrıntı, belirsizlik, hitap, mizah ve sonraki adım biçimini belirler.
- `app/davranis/motor.py` bu iletişim seçimini gerçek prompt ekine bağlar. İletişim seçici araç çalıştırmaz, yetki vermez ve gerçek veri üretmez.
- `tests/test_jarvis_iletisim.py` ile kriz, risk, analiz, operasyon, prompt entegrasyonu ve kaynak kataloğu sınırları test edilir.
- JR-01…JR-28 için `partial` ve `planned` durumları açıkça ayrıldı; henüz uçtan uca uygulanmayan yetenekler tamamlandı diye sunulmadı.


## 26 Kasım 2026 — P4.3.1 JARVIS kaynak atıf incelemesi

- İkinci okuma (`references/jarvis/ikinci_okuma_tam_analizi.md`) 93 kayıtta konuşmacı atfı sorunları işaretledi. Web kaynaklarıyla doğrulanabilenler kontrol edildi: IM2-07 (Natasha), IM2-25 (Tony/Natasha), IM3-03 ('siesta' cümlesi Tony'nin). IMDb'ye erişilemediği için IM1-07, IM2-26, IM3-17 ve kayıt çelişkileri (IM1-19/20, IM3-23) doğrulanamadı; 'tartışmalı/doğrulanamadı' olarak etiketlendi, silinmedi.
- `references/jarvis/davranis_katalogu.json` (şema 4): 9 sahneye `attribution_review`, katalog düzeyinde `attribution_summary`, gereksinimlerde `excluded_evidence`. 93 sahne sayısı değişmedi.
- `references/jarvis/gereksinimler.json` (şema 2) ve `docs/JARVIS_GEREKSINIM_IZLENEBILIRLIK.md`: JR-02, JR-06, JR-11, JR-18 kanıt listelerinden dışlanan sahneler çıkarıldı (`source_review`); JR-26 bu hataları negatif örnek olarak aldı.
- `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md`: tarihsel metin değiştirilmeden başına "0.1 Atıf düzeltmeleri" bölümü eklendi.
- Yeni test: `tests/test_jarvis_atif_incelemesi.py` (7 test). `map.md` 3.4 ve README güncellendi.
- Uygulama kodu, prompt ve davranış katmanları değişmedi.
- Bilinen: bu ortamda `cmudict` kurulu olmadığından `tests/test_en2tr.py` 20 hata verir (kod hatası değil, eksik paket).

## 26 Kasım 2026 — "Ember" / "Hey Ember" sesli uyandırma yeniden etkin (P4.3.2)

- Kullanıcı kararı: JARVIS tarzı Ember, "Hey Ember" / "Ember" deyince dinlemeli. v7'deki "ürün kararıyla kapalı" durumu kaldırıldı.
- `app/ember_arayuz.pyw`: `/uyan` (ac, ad, dur, kisayol, mikrofon_ac/kapat), `/mikrofon` ve `/nabiz` (`uyan`, `uyanici`) yeniden bağlandı; EMBER konuşurken gelen "ad" yok sayılır; komut 500 karakterle sınırlı; uzak istemci uçlara erişemez ve `/nabiz` içinde uyandırma verisi görmez. `uyandirici_baslat()` Windows'ta `ember_uyanici.py --yonetilen` başlatır; aynı sürümde çalışan dinleyiciye dokunmaz.
- `app/web/arayuz.html`: mikrofon düğmesi/durumu, uyandırma komutunu mesaj olarak gönderme (pencereyi açan komut kaybolmaz), telefonda gizleme.
- `app/ember_uyanici.py`: ilk çalıştırmada mikrofon açık gelir; sonraki tercih saklanır.
- `app/cekirdek/yetenek_kaydi.py`, `app/config/yetenekler.json`: `speech.input` artık `speech_input` denetleyicisiyle gerçek duruma bağlı (paket/model/durum dosyası).
- `KUR.bat`/`KURULUM.bat`: `requirements-mic.txt` ve Türkçe Vosk modeli (`vosk-model-small-tr-0.3`) kurulumu; hata hoparlör kurulumunu bozmaz. `UYANICI.bat`, `UYANICI_KUR.bat`, `UYANICI_KALDIR.bat`, `MIKROFON_TEST.bat`, `MIKROFON_SIFIRLA.bat` gerçek işlevlerine döndürüldü.
- Testler: 23 atlanan uyandırıcı entegrasyon testi etkinleştirildi; `test_uyan_sunucu.py` ve `test_windows_python_kurulumu.py` yeni davranışa göre güncellendi, uzak istemci/yerel uç testleri eklendi.
- Doğrulanmadı: gerçek Windows mikrofonu, Vosk Türkçe "Ember" tanıma kalitesi, `.bat` betikleri (Windows'ta çalıştırılmadı).

## 27 Kasım 2026 — P4.3.3 ortak not hafızası (proje dışı)

- Kullanıcı kararı: ortak hafıza EMBER proje klasörünün dışında olsun, proje silinince gitmesin. Telefon ilk aşamada bas-konuş (PWA), müzik Spotify olacak; bu ikisi henüz yapılmadı.
- `app/kisisel_hafiza.py`: notlar `~/EMBER_Hafiza/notlar.jsonl` içinde (konum `EMBER_HAFIZA_DIZINI` ya da `app/data/hafiza_konumu.json` ile değişir). Proje klasörü içindeki konum reddedilir. Yalnızca ekleme; silme, "sil" satırı ekler.
- Komutlar: `not al: ...`, `notla ...`, `bunu/şunu hatırla ...`, `notlarım`, `not ara ...`, `son notu sil`, `not sil <kod>`, `hafıza nerede`. PC ve telefon (uzak oturum) aynı notlara yazar; kayıtta kaynak "pc" ya da "telefon".
- Güvenlik: komutlar `cevapla()` içinde, kullanıcının kendi mesajı belirli ifadeyle başlıyorsa modele gitmeden çalışır. Modelin hafızaya yazması mümkün değil; notlar modele otomatik verilmez. Araç katmanının "yazma = onay" kuralına dokunulmadı.
- `speech`/yetenek kaydı: `memory.notes` + `personal_notes` denetleyicisi. Testler: `tests/test_kisisel_hafiza.py`, `tests/test_uyan_sunucu.py` (+1).
- Bilinen: not içeriği henüz modelin bağlamına girmiyor ("geçen hafta ne not almıştım" LLM'e sorulamaz, yalnızca `not ara`). Graf/anlamsal hafıza (Cognee) sonraki katman.

## 27 Kasım 2026 — P4.3.4 telefonda bas-konuş
- `app/telefon_ses.py` (yeni): telefondan gelen 16 kHz PCM16 kaydı bu bilgisayarda yerel Vosk ile metne çevirir; ses yalnızca bellekte tutulur, diske/günlüğe yazılmaz. 0,2–30 sn sınırı, aynı anda tek çeviri.
- `POST /ses-metin` (`ember_arayuz.pyw`): uzak (Tailscale) istemciye açık, `X-Ember` ve kaynak denetimi geçerli; `application/octet-stream` dışını reddeder.
- `Permissions-Policy`: mikrofon yalnızca uzak (telefon) oturumunda `(self)`, bilgisayar penceresinde `()` kalır. PC mikrofonu hâlâ uzaktan yönetilemez.
- `/nabiz`: uzak istemciye `telefon_ses_metin` {hazir, neden} ve `telefon_sesi: tarayici_tts`.
- `arayuz.html`: yalnızca telefonda "Konuş" düğmesi (dokun-başla, dokun-bitir, en çok 20 sn); metin normal mesaj gibi gider, cevap telefonun `speechSynthesis` (tr-TR) sesiyle okunur.
- Testler: 3 yeni sunucu testi; toplam yerel sonuç `415 passed, 20 failed` (20 hata `cmudict` eksikliği).
- Doğrulanamadı: gerçek telefon mikrofonu, HTTPS izin istemi, gerçek Vosk tanıma kalitesi, telefon Türkçe TTS sesi. Eller serbest "Hey Ember" telefonda henüz yok (web sayfası arka planda dinleyemez).

## 27 Kasım 2026 — P4.3.5 telefon eylemleri (Spotify, alarm, zamanlayıcı, kronometre)
- `app/telefon_eylem.py` (yeni): "alarm kur 7:30", "yedi buçuk alarm kur", "5 dakika sayaç kur", "müzik aç", "Spotify'da X çal", "kronometre" komutlarını modele gitmeden tanır. Yalnızca telefondan gelen mesajda eylem üretir; bilgisayarda bunun telefona yönelik olduğunu söyler.
- Güvenlik: eylem kendiliğinden çalışmaz. Cevapta bir "Aç" düğmesi çıkar, kullanıcı dokunur. Hem sunucu hem sayfa bağlantıyı izin listesine karşı denetler (`spotify:`, `open.spotify.com`, yalnızca `SET_ALARM`, `SET_TIMER`, `SHOW_ALARMS` intent'leri).
- Sınırlar: Spotify çalmayı başlatmaz, aramayı açar (sonuca dokunmak gerekir). Android'de kronometreyi başlatan standart bir bağlantı yok; Saat uygulaması açılır. Alarm/zamanlayıcı ekranının önceden dolması Chrome ve Saat uygulamasına bağlıdır, gerçek telefonda doğrulanmadı.
- Testler: 7 yeni birim, 2 yeni sunucu testi; yerel sonuç `424 passed, 20 failed` (20 hata `cmudict`).
