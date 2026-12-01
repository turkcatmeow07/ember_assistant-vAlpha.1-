# JARVIS → EMBER Gereksinim İzlenebilirliği

Bu belge, `references/jarvis/JARVIS_DERIN_METIN_ANALIZI.md` içindeki 93 seçilmiş sahneden çıkarılan 28 gereksinimi Ember modüllerine bağlar.

**Önemli:** `partial`, ilgili yönerge veya altyapının bir bölümünün bulunduğunu belirtir; uçtan uca gereksinim tamamlandı demek değildir. `planned`, ilgili mekanizmanın henüz bulunmadığını belirtir.

| ID | Gereksinim | Kaynak kayıtları | Ember bağlantısı | Durum | Açık boşluk |
|---|---|---|---|---|---|
| JR-01 | Ortam özeti konum ve kullanıcı ilgisine göre seçilmeli | IM1-01 | app/cekirdek/zaman.py; app/cekirdek/world_state.py | planned | Hava, konum ve takvim adaptörleri henüz bağlı değil. |
| JR-02 | Yetki persona dışında politika katmanında belirlenmeli | IM1-02 | app/araclar/kayit.py; app/prompts/guvenlik_politikasi.txt | partial | Araç izinleri mevcut; tüm işlem aileleri için tek merkezî politika motoru henüz tamamlanmadı. |
| JR-03 | İş sırasında bulunan ilgili teknik sorun ayrıca bildirilmeli | IM1-03 | app/araclar/; app/davranis/iletisim_profili.py | partial | İletişim yönlendirmesi eklendi; araç bulgularını ortak yapılandırılmış sonuçta toplama eksik. |
| JR-04 | Hazır olma iddiası gerçek servis sağlığına dayanmalı | IM1-04; IM1-08; IM1-11 | app/cekirdek/yetenek_kaydi.py | partial | Bazı yetenekler denetleniyor; bütün servisler için sağlık adaptörleri yok. |
| JR-05 | Önemli veri saklama/aktarım kararlarında gerekli onay sorulmalı | IM1-05; IM1-06 | app/araclar/kayit.py; app/ember_depo.py | partial | Araç riskleri var; genel karar/onay yaşam döngüsü tamamlanmadı. |
| JR-06 | Ziyaretçi/arama gibi olaylarda bildir ve cevap kararını kullanıcıya bırak | IM2-16 | app/cekirdek/event_bus.py; app/cekirdek/notification_center.py | partial | Olay/bildirim altyapısı var; ziyaretçi ve telefon olay adaptörleri yok. |
| JR-07 | Basit komutlarda kısa ve doğru işlem onayı ver | IM1-09; IM1-10; IM2-17 | app/davranis/iletisim_profili.py; app/davranis/modlar/ | partial | İletişim kaydı seçiliyor; tüm araç sonuçları ortak ACK sözleşmesine bağlanmadı. |
| JR-08 | Devam eden, tamamlanan ve başarısız işler ayrı durum olmalı | IM1-12; IM1-14; IM1-26 | app/ember_depo.py; app/cekirdek/event_bus.py | partial | Görev/depo ve olay altyapısı var; genel görev state machine tamamlanmadı. |
| JR-09 | Risk ve eksik önkoşullar somut veriyle bildirilmeli | IM1-15; IM1-17; IM1-32 | app/davranis/katmanlar/04_risk_ve_yetki.txt; app/araclar/kayit.py | partial | İstem yönlendirmesi var; ortak ölçülebilir risk değerlendirme motoru yok. |
| JR-10 | Ölçüm, tahmin ve çıkarım dilde ayrılmalı | IM1-16; IM1-17; IM1-29 | app/cekirdek/world_state.py; app/cekirdek/context.py; app/davranis/katmanlar/05_dogruluk_ve_ozdenetim.txt | partial | Dünya olguları kaynak/güven taşır; tüm araç sonuçları aynı provenance sözleşmesini kullanmıyor. |
| JR-11 | Takdir somut katkı ve kanıta bağlanmalı | IM1-18; IM2-14 | app/davranis/katmanlar/06_iletisim_mimarisi.txt | partial | Yönerge var; sosyal yanıtın kanıta bağlılığını otomatik ölçen test seti sınırlı. |
| JR-12 | Amaç belirsizse tek, hedefe yönelik soru sorulmalı | IM2-09; IM2-10 | app/davranis/katmanlar/02_muhakeme_ve_karar.txt | partial | Kural prompt'ta var; yapılandırılmış eksik-bilgi/clarification motoru yok. |
| JR-13 | Kaynak kapsamı ve kayıt yokluğu açıkça belirtilmeli | IM1-21; IM2-06; IM3-07 | app/davranis/katmanlar/05_dogruluk_ve_ozdenetim.txt; app/davranis/iletisim_profili.py | partial | İletişim politikası kaynak sınırını ister; araç kaynak metadata standardı eksik. |
| JR-14 | Teorik uygunluk ile pratik uygulanabilirlik ayrı değerlendirilmeli | IM2-11 | app/davranis/katmanlar/02_muhakeme_ve_karar.txt | partial | Muhakeme yönergesi var; ayrı fizibilite çıktısı/veri modeli yok. |
| JR-15 | İşlem aşamaları ve ara sonuçlar raporlanmalı | IM2-12; IM2-15 | app/cekirdek/event_bus.py; app/ember_depo.py | partial | Olay altyapısı var; tüm araçlar ortak ilerleme olayları yayınlamıyor. |
| JR-16 | Başarısız işlem tamamlanmış gibi sunulmamalı | IM2-20; IM2-23 | app/davranis/katmanlar/05_dogruluk_ve_ozdenetim.txt; app/cekirdek/yetenek_kaydi.py | partial | Kural ve yetenek denetimi var; tüm araçların sonuç enum'u ortak değil. |
| JR-17 | Yerel komutun arkasındaki kullanıcı amacı yorumlanmalı | IM2-10; IM3-10 | app/davranis/katmanlar/02_muhakeme_ve_karar.txt | partial | Prompt yönergesi var; ayrı niyet/plan modeli yok. |
| JR-18 | Mizah ortak bağlamdan doğmalı ve görevi bozmamalı | IM1-06; IM1-23; IM1-24; IM2-09; IM3-11 | app/davranis/motor.py; app/davranis/iletisim_profili.py | partial | Mizah uygunluğu seçiliyor; bağlam dayanağını doğrulayan model değerlendirmesi yok. |
| JR-19 | Kullanıcı tercihleri küçük gündelik ayrıntılar dahil gizlilikle saklanmalı | IM3-12 | app/kullanici/profil_yoneticisi.py; app/kullanici/profil/ | partial | Düzenlenebilir profil var; otomatik epizodik/semantik hafıza üretimi yok. |
| JR-20 | Kriz bildirimi öncelik sıralı, kısa ve ölçüme dayalı olmalı | IM3-13; IM3-15; IM3-22; IM3-24 | app/davranis/modlar/kriz.txt; app/davranis/iletisim_profili.py | partial | Kriz iletişim kaydı var; gerçek sensör/olay verisiyle tam kriz orkestrasyonu yok. |
| JR-21 | Sistem olgunluğu ve kullanım amacı ayrı bildirilmelidir | IM3-14 | app/cekirdek/yetenek_kaydi.py; app/config/yetenekler.json | partial | Yetenek durumu var; olgunluk/readiness seviyeleri tüm yeteneklerde tanımlı değil. |
| JR-22 | Bilinen protokol/terim hafızadan tanınmalı; yüksek etkide onay alınmalı | IM3-25; IM3-30 | app/kullanici/; app/araclar/kayit.py | planned | Prosedürel hafıza ve ortak onay kapısı henüz yok. |
| JR-23 | Kendi servis arızasını fark edip raporlamalı | IM3-16; IM3-19 | app/cekirdek/yetenek_kaydi.py; app/cekirdek/telemetry_service.py | partial | Bazı servis/sensör denetimleri var; tüm kritik servisler için health supervisor yok. |
| JR-24 | Girdi kaynağı güvenilirliği sonuç olasılığından ayrı gösterilmeli | IM3-20 | app/cekirdek/world_state.py; app/cekirdek/context.py | partial | WorldState kaynak/güven taşır; araç çıktıları için ortak kaynak kalite modeli eksik. |
| JR-25 | Ara sonuç geldikçe araştırma/iz sürme durumu güncellenmeli | IM2-18; IM2-20; IM3-08; IM3-09 | app/araclar/; app/cekirdek/event_bus.py | planned | Genel artımlı araştırma durumu ve devam eden arama kaydı yok. |
| JR-26 | Üçüncü kişilerin rolü ve konuşmacı atfı doğru tutulmalı | IM2-07; IM2-25; IM3-03; IM3-28 | app/kullanici/profil/; app/davranis/iletisim_profili.py | planned | Kişi/rol grafı ve konuşmacı atıf sistemi henüz yok. Konuşmacısı belirsiz girdi 'doğrulanmadı' etiketiyle taşınmalı, tahminle birine atfedilmemeli. |
| JR-27 | Kullanıcı kararına saygı ile teknik itiraz birlikte bulunmalı | IM1-15; IM2-21; IM3-01 | app/davranis/katmanlar/02_muhakeme_ve_karar.txt; app/davranis/katmanlar/04_risk_ve_yetki.txt | partial | Karar/itiraz yönergesi var; tek seferlik itirazı görev yaşam döngüsüne bağlama eksik. |
| JR-28 | Görev sonunda sonuç ve mantıklı sonraki adım sunulmalı | IM1-14; IM1-26; IM2-15; IM3-30 | app/davranis/iletisim_profili.py; app/ember_depo.py | partial | İletişim seçimi eklendi; tüm görev araçları ortak kapanış raporu üretmiyor. |

## Kaynak atıf incelemesi (26 Kasım 2026)

İkinci okuma (`references/jarvis/ikinci_okuma_tam_analizi.md`) 93 kaydın bir kısmında konuşmacı atfı sorunları buldu. Doğrulanabilenler web kaynaklarıyla kontrol edildi; sonuç `references/jarvis/davranis_katalogu.json` içinde sahne başına `attribution_review` olarak tutulur.

| Sahne | Durum | Doğrulama | Sonuç |
|---|---|---|---|
| IM2-07 | J.A.R.V.I.S. değil | doğrulandı | Konuşan Natasha Romanoff. JR-02 kanıtından çıkarıldı. |
| IM2-25 | J.A.R.V.I.S. değil | doğrulandı | Teşekkür Tony'nin, devamı Natasha'nın. JR-11 kanıtından çıkarıldı. |
| IM3-03 | kısmen | doğrulandı | 'Siesta' cümlesi Tony'nin. JR-18, B07, B08 kanıtından çıkarıldı. |
| IM3-28 | kısmen | dosya notu | İlk cümle Rhodey'in; 'Ready sir?' J.A.R.V.I.S.'in. |
| IM1-07 | tartışmalı | doğrulanamadı | Pepper olası. JR-06 ve B02/B12 kanıtından çıkarıldı. |
| IM2-26 | tartışmalı | doğrulanamadı | Natasha olası. Hiçbir gereksinimde kanıt değildi. |
| IM3-17 | tartışmalı | doğrulanamadı | IMDb'ye göre 'Operator' (otomatik ses). B11 kanıtından çıkarıldı. |
| IM1-19, IM1-20 | kaynak çelişkisi | doğrulanamadı | 'Yes' konuşmacısı iki kayıtta çelişiyor; kanıt olarak kalır, notla. |
| IM3-23 | eksik kayıt | doğrulanamadı | İki cevap arasındaki Tony sorusu eksik; kanıt olarak kalır, notla. |

Kural: `jarvis_degil` ve `tartismali` sahneler pozitif J.A.R.V.I.S. kanıtı sayılmaz; `tests/test_jarvis_atif_incelemesi.py` bunu denetler. 'Doğrulanamadı', 'yanlış' demek değildir; konuşmacı kaynaktan görülene kadar kanıt dışı tutulur.

## Uygulama önceliği

1. **P4.3 (bu sürüm):** iletişim kaydını davranış modundan ayrı ve deterministik seçmek; kaynak analizini depoya almak; 28 gereksinimi izlenebilir yapmak.
2. **P4.4:** araç sonuçları için ortak `ToolResult`/kanıt sözleşmesi (durum, kaynak, zaman, güven, bulgular, hata) ve görev yaşam döngüsü.
3. **P4.5:** niyet/eksik bilgi çözümleyicisi ve tek-soru karar noktası; yetki/onay akışına bağlamak.
4. **P4.6:** servis sağlık gözetimi, olay adaptörleri ve proaktif bildirimlerin gerçek Windows kabul testleri.
5. **P5:** kalıcı epizodik/semantik/prosedürel hafıza; profil dosyalarıyla karıştırmadan kullanıcı denetimi altında.

## Sınırlar

Filmdeki sınırsız erişim, saldırı protokolleri, gerçek olmayan sağlık teşhisi, insanî yorgunluk iddiası ve mutlak erişilebilirlik Ember'a aktarılmaz. Kaynak 93 seçilmiş sahnedir; tüm filmlerin tam diyalog dökümü değildir.
