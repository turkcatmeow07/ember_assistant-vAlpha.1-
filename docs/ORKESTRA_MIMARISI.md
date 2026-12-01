# EMBER — Şef / Orkestra / Hakem Mimarisi (Aşama 7B)

**Sürüm:** 0.1  
**Tarih:** 30 Kasım 2026  
**Durum:** Tasarım belgesi. 7B.1 iş boyutu kararı (`app/hakem.py`) kodlandı, Şef'e bağlı değil; aynı modüldeki sınırlı hassas desen denetleyicisi router'ın son kapısında kullanılıyor. 7B.2a politikası ve 7B.2b kayıt/filtre/yerel ayar temeli bağlı; ana yerel sohbette dar kapsamlı, tek kullanımlık veri gönderim onayı da uygulanıyor. 7B.2c'nin süreç içi istek/429/etkinlik gözlemi bağlı; gerçek kota kaynağı ve Şef entegrasyonu tamamlanmadı. Genel PII sınıflandırması da eksik.  
**Bağlı belgeler:** `docs/PROJE_PLANI.md` (Aşama 7 ve 7B), `AGENTS.md` (agent/araç yetkisi, model router kuralları), `docs/EMBER_CORE_MIMARISI.md` (WorldState/telemetri).

## 1. Amaç

Ember'ı tek bir sohbet botundan, bir şefin yönettiği orkestraya çevirmek: iş küçükse Ember kendisi cevaplar, büyükse birden çok agent aynı anda çalışır, sonuçlar denetlenip tek sesle (Ember'ın kişiliğiyle) kullanıcıya döner. Her şey **ücretsiz katmanlarla** çalışabilmeli; ücretli kullanım yalnız kullanıcı açarsa devreye girmeli.

## 2. Roller

"Judge" iki ayrı iş olduğu için ikiye ayrıldı: **Hakem** işin boyutuna karar verir, **Eleştirmen** çıktıyı denetler.

| Rol | Görev | Model çağırır mı | Durum |
|---|---|---|---|
| Şef (Orkestra yöneticisi) | Hakem kararını uygular; işçileri başlatır, bütçe/iptal/süreyi izler, sonuçları toplar | Hayır (koordinasyon kodu) | PLANLANDI (7B.4) |
| Hakem | İsteği puanlar; `dogrudan / uzman / paralel / orkestra` seviyesi, işçi rolleri, paralellik ve tahmini çağrı sayısını belirler | Hayır (kural tabanlı, ücretsiz) | İş boyutu KODLANDI, Şef'e bağlı değil (7B.1); hassas desen tarayıcısı router'a bağlı |
| Planlayıcı | Yalnız `orkestra` seviyesinde işi bağımsız alt işlere böler (katı JSON) | Evet (1 çağrı) | PLANLANDI (7B.4) |
| İşçi | Mevcut agent profilleri (`agent_calistir`) tek odaklı alt işi yapar | Evet | KISMİ (agent'lar var; okuma araçları yok) |
| Eleştirmen | İşçi çıktılarını tutarlılık, kaynak ve enjekte edilmiş talimat açısından denetler | Evet (1 çağrı) | PLANLANDI (7B.5) |
| Ember (sözcü) | Nihai cevabı kişiliğiyle birleştirir; kanıt ve kullanılan sağlayıcıyı bildirir | Evet (1 çağrı) | MEVCUT (sohbet hattı) |

## 3. Akış

```text
Kullanıcı isteği
   └─ router.siniflandir() ──► sinif (sohbet/kod/duygusal)
        └─ Hakem.degerlendir(mesaj, sinif, mod, kaynak_baskisi, saglayici_yuvasi, kota_butcesi)
             ├─ dogrudan ─► mevcut router.akis_denetimli() (agent yok)
             ├─ uzman    ─► tek agent_calistir.calistir()
             ├─ paralel  ─► Şef: 2-3 işçi eşzamanlı ─► Ember birleştirir
             └─ orkestra ─► Şef: Planlayıcı ─► işçiler eşzamanlı ─► Eleştirmen ─► Ember birleştirir
   Her adım: model politikası (free_only/free_first/inherit), iptal, süre/token bütçesi, metadata audit
```

Hakem yalnız **öneri** üretir. Araç yetkisi, onay ve ücret izni ayrı kapılardan geçer.

## 4. Ücretsiz-öncelikli işletim

| Mod | Model politikası | Ücretliye düşer mi | Kim açar |
|---|---|---|---|
| `ucretsiz` (varsayılan) | `free_only` | Hayır, hiçbir koşulda | — |
| `dengeli` | `free_first` | Ücretsizler yanıt vermezse evet; panel bunu açıkça gösterir | Kullanıcı |
| `ucretli` | `inherit` | Kullanıcının seçtiği rota | Kullanıcı |

Kurallar (AGENTS.md ile aynı):

- Fiyatı bilinmeyen (`unknown`) model ücretsiz sayılmaz. `free_only`'de boş rota durumunda `unknown/paid` sağlayıcıya düşmek yasaktır.
- Child/işçi görevler varsayılan `free_only`; gevşetme yalnız parent profildeki açık izinle olur.
- "Ücretsiz" burada **ücretsiz bulut API katmanları** demektir. 4 GB RAM'li i3-8100 makinede faydalı bir yerel LLM ana yol değildir; yerel model yalnız kullanıcı açıkça seçerse kullanılır.
- Ücretsiz katmanların kotası, hız sınırı ve veri politikası değişebilir; hiçbiri garanti gibi gösterilmez.

**Veri sınıfı ve kişisel veri modları (7B.2):** Sağlayıcı kaydı `veri_sinifi` (`dogrulanmis_gizli` / `egitimde_kullanilabilir` / `bilinmiyor`) ve isteğe bağlı `kisisel_veri_modu` alanlarını saklar; alanı olmayan sağlayıcı `bilinmiyor`dur. Genel mod ayrıca `app/data/veri_ayari.json` içinde tutulur. Yerel adres (localhost) sınıfı yükseltmez: yerel bir yönlendirici (ör. 9Router) isteği bulut sağlayıcıya iletebilir. Kişisel veya hassas isteklerin rota kararı şu an gerçek router'da uygulanır; kişisel işareti hafıza araçları/agent görevleri ve seçili açık profil bağlamından gelebilir. `app/hakem.hassas_veri_var()` kullanıcı mesajında kart benzeri uzun sayı, TR IBAN, birkaç yaygın API anahtarı öneki ve açık parola ifadeleri için sınırlı bir desen taraması yapar. Bu tam DLP değildir; geçmiş, özel istemler ve her tür kişisel bilgi için kapsamlı sınıflandırma sağlamaz. Kullanıcı onayı gerektiren modlar aşağıdaki gibi kalır (karar, 30 Kasım 2026):

| Mod | Davranış |
|---|---|
| `blocked` (varsayılan) | Kişisel görev doğrulanmamış sağlayıcıya hiç gitmez |
| `needs_approval` | Router'da seçili rotada izinli sağlayıcı kalmadıysa ana yerel sohbet, tam POST JSON gövdesini gösterip bu sağlayıcıya tek kullanımlık onay sorar. Onay 120 saniye geçerlidir; tek sağlayıcı/tek istek, tekrar ve fallback yoktur. Başka çağrı yolları kapalı kalır. |
| `always_allow` | Kullanıcı doğrulanmamış sağlayıcıya kişisel veri göndermeye izin verdi; hassas veri için yine her seferinde önizleme/onay gerekir |

Genel varsayılan mod vardır; sağlayıcı kaydındaki `kisisel_veri_modu` onu o sağlayıcı için ezer (hem gevşetebilir hem sıkılaştırabilir). Geçersiz mod veya sınıf fail-closed okunur (`blocked` / `bilinmiyor`). Router yalnız `izinli` sağlayıcıları dener; `onay_gerekli` sağlayıcıyı sessizce seçmez ve onaysız fallback eklemez. İzinli sağlayıcı varsa o rota izlenir; hiçbiri yoksa yalnız yerel ana sohbet callback'i ilk uygun `onay_gerekli` sağlayıcı için tam POST JSON gövdesi, adres, model ve maliyet sınıfı önizlemesi açar. Kullanıcı onaylarsa sağlayıcı ayarı/anahtarı/veri politikası yeniden doğrulanır ve aynı gövde tek sefer gönderilir; ret, iptal, timeout, ayar değişikliği veya audit hatası gönderimi kapatır. URL'de userinfo/query/fragment varsa önizleme reddedilir. `agent`, uzak ve callback almayan doğrudan router çağrıları kapalı kalır; veri onayı araç veya dış eylem izni değildir. `dogrulanmis_gizli` sağlayıcı kişisel/hassas istek için izinlidir; doğrulanmamış sağlayıcıdaki hassas veri `always_allow` olsa da onay ister. Genel mod ve sağlayıcı sınıfı/özel modu yerel panelden düzenlenebilir; kullanıcıya ürün metni seçenekleri açıklar. Olay deposu yalnız onay kimliği, sağlayıcı/model etiketi, karar durumu, veri türü/maliyet sınıfı ve önizleme uzunluğu gibi allowlist üstveriyi saklar; gövde RAM'de kalır. Genel sınıflandırma ve audit geçmişinin UI listesi hâlâ eksiktir.

## 5. Paralellik

Paralelliğin gerçek darboğazı RAM değil **ücretsiz kota**dır (dakikalık/günlük istek sınırı). İşçiler ağ cevabı beklediği için hafiftir; ama aynı sağlayıcıya üç eşzamanlı istek 429 doğurur.

```text
paralellik = min(plandaki iş sayısı, boş sağlayıcı yuvası, kaynak sınırı, MAX_PARALEL)
```

- **Sağlayıcı yuvası:** şu an soğumada olmayan, mod politikasına uyan sağlayıcı sayısı. Yuva 2'den azsa paralellik yoktur (hakem `yetersiz_yuva` ile `uzman`a düşürür).
- **Kaynak baskısı:** mevcut telemetri (`system.memory`, `system.cpu` WorldState olguları) yüksekse yeni paralel iş açılmaz.
- **Kota bütçesi:** hakem tahmini model çağrısını (`paralel` = işçi+1, `orkestra` = işçi+3) kalan kota bütçesiyle karşılaştırır; sığmazsa seviyeyi kademeli düşürür.
- Bugünkü sabit sınırlar (`agent_devir.py`): 2 eşzamanlı, parent başına 3 child, derinlik 2, child başına 256 çıktı tokenı. Bunları artırmak `agent_devir.py`, `AGENTS.md`, `map.md` ve testlerde birlikte değişiklik ister; hakem `VARSAYILAN_PARALEL = 2` ile bu sınırlara uyar.

### 5.1 7B.2c kota kaynağı incelemesi (30 Kasım 2026)

- Groq'un resmi [rate-limit belgesi](https://console.groq.com/docs/rate-limits), gerçek API yanıtlarında kalan günlük istek (`x-ratelimit-remaining-requests`) ve dakikalık token (`x-ratelimit-remaining-tokens`) başlıklarını tanımlar. Bunlar hesap/model limitlerinin anlık gözlemidir; eşzamanlı istek yuvası veya gelecekteki bir işin çağrı bütçesi değildir.
- OpenRouter'ın resmi [`GET /api/v1/key` belgesi](https://openrouter.ai/docs/api/api-reference/api-keys/get-current-api-key) kalan ücretsiz model günlük isteğini ve anahtar harcama bakiyesini (`limit_remaining`) gösterir. Yanıttaki `rate_limit` alanı kullanımdan kalkmıştır. Günlük ücretsiz istek sayısı, dakikalık ücretsiz limitleri, sağlayıcıya özgü limitleri veya eşzamanlı yuvaları açıklamaz.
- OpenAI uyumlu genel `/models` listesi kota sözleşmesi sunmaz. Bu kopyada `app/data/apiler.json` bulunmadığı için kullanıcıya ait etkin bir hesap/anahtar üzerinden çalışma zamanı kaynağı da doğrulanamadı. İçerik isteği gönderilmedi ve kota uç noktası çağrılmadı.
- **Karar:** Bu sinyallerden `kota_butcesi` ya da `saglayici_yuvasi` türetilmeyecek. `kota_defteri.gorunum()` kalan kotayı `None`/`bilinmiyor` tutar; kota bütçesi bilinmeyince Hakem `dogrudan` döner. `app/agent_calistir.py` bu kararı child araç şemasını sunmadan önce uygular ve handoff'u içeriksiz ret olayıyla kaydeder. Kapasitesi ölçülmemiş sağlayıcılar paralel yuvaya sayılmaz. Resmi veri yalnız kendi boyutu, kaynağı ve gözlem zamanı ile görüntülenebilir; çağrı bütçesi ve yuva kararı için tam ilgili limitlerin kapsamı, tazeliği ve hesap paylaşımı ayrıca doğrulanmalıdır.

## 6. Mevcut durum envanteri (30 Kasım 2026 kod incelemesi)

**Var ve kullanılabilir:**

- Çoklu sağlayıcı yönlendirme: `router.py` + `combo.py` (fallback, round_robin, weighted, free_first, iç içe combo), 429/404/5xx soğutma, maliyet etiketi `free/paid/unknown`, `free_only` politikası.
- Agent altyapısı: kullanıcı profilleri (`agent_profilleri.py`), tek görev yürütme (`agent_calistir.py`), sınırlandırılmış alt görev yürütücüsü (`agent_devir.py`), tek kullanımlık onay kuyruğu, metadata audit, iptal ve süre bütçesi. Sağlayıcı kota kaynağı bilinmediği için Hakem kapısı bugün child handoff'u durdurur.
- Telemetri/WorldState/EventBus, bildirim merkezi, hatırlatıcılar, ses hattı, PWA ve Tailscale erişimi.

**Yok veya yetersiz (orkestra için engeller):**

1. **Şef yok.** Devir yalnız model kendi isteğiyle, profilde elle seçilmiş allowlist üzerinden yapılır; plan, iş grafiği veya sonuç birleştirme katmanı yok.
2. **Şef ve genel iş boyutu uygulaması yok.** `app/agent_calistir.py`, child şemasını sunmadan önce Hakem'i kota/source-pressure girdileriyle çağırır; kota bütçesi `None` olduğundan karar `dogrudan` kalır ve child handoff fail-closed engellenir. Bu dar kapı, görevleri otomatik seçen Şef veya planlayıcı değildir. `router.siniflandir` yalnız üç regex sınıfı (sohbet/kod/duygusal) üretir; agent profilini kullanıcı seçer.
3. **İşçiler araç kullanamıyor.** Profil doğrulaması `tool_access = none` zorlar; agent yalnız onay önerisi ve devir şemalarını görür. Web araması veya hafıza okuma gibi `risk="okuma"` araçlar işçilere açık değil. Araştırma işçisi bu yüzden bugün anlamlı iş yapamaz.
4. **Sağlayıcı kota bilgisi kısmi.** `app/kota_defteri.py` gerçek LLM HTTP isteklerini, 429 geçmişini ve anlık etkin istekleri süreç içinde ölçer; ham istek/yanıt saklamaz. 7B.2c incelemesinde Groq'un istek/token yanıt başlıkları ile OpenRouter'ın anahtar durum uç noktası resmi olarak doğrulandı; bunlar eşzamanlı yuva ve her iş için güvenli model çağrısı bütçesi sağlamıyor. Etkin sağlayıcı yapılandırması bulunmadığından bu kaynaklar çalışma zamanında da doğrulanamadı. Kalan kota `bilinmiyor` kalır; kota bütçesi bilinmiyorsa Hakem doğrudan seviyeye iner. Sağlayıcı yuvası ve kota bütçesi fail-closed kalır.
5. **Veri gönderim onayı sınırlı kapsamda var.** Ana yerel `/sor` sohbetinde seçili rotada izinli sağlayıcı kalmadığında, `needs_approval` veya doğrulanmamış sağlayıcıya gönderilecek hassas veri için sağlayıcı/model/adres/maliyet ve tam POST JSON gövdesi gösterilir. Onay 120 saniye ve tek sağlayıcı/tek çağrı içindir; sağlayıcı ayarı değişirse, ret/iptal/süre/audit hatasında gönderim durur ve fallback yapılmaz. Uzak, agent ve callback alamayan doğrudan router çağrıları kapalı kalır. Gövde RAM'de, karar üstverisi EventStore'dadır. Kullanıcıya dönük geçmiş listesi ve genel PII sınıflandırması yoktur. Doğrulanmış gizli sınıfı kullanıcı kaynağa dayanarak seçer; Ember otomatik doğrulamaz.
6. **Eleştirmen ve birleştirme yok.** Child çıktısı parent'a güvenilmeyen veri olarak döner ama sistematik doğrulama adımı yok.
7. **Görev kalıcılığı yok.** Orkestra çalışmaları süreç belleğinde; kapanınca belirsiz kalır (PROJE_PLANI Aşama 8).
8. **Gözlem yok.** Hangi işçinin hangi sağlayıcıyla, ne kadar sürede, kaç çağrı harcadığını gösteren orkestra görünümü yok.
9. **Bu kopyada gerçek yapılandırma yok.** `app/data/` içinde `apiler.json`, `combolar.json`, `agent_profilleri.json` bulunmuyor; gerçek sağlayıcı/agent kurulumu bu makinede görülemedi.

## 7. Değişmez kurallar

1. **Orkestra yeni yetki doğurmaz.** Şef, hakem ve planlayıcı çıktısı izin değildir; araç/onay kapısı (`araclar/kayit.py`, `agent_onay.py`) tek yetki kaynağı kalır.
2. **Çocuk yetkisi üstünü aşmaz.** İşçi onay önerisi veya araç devralmaz; okuma araçları açılırsa yalnız profilde açıkça seçilmiş `risk="okuma"` araçlarıyla sınırlı kalır.
3. **Fail-closed.** Hakem, kota defteri veya veri sınıfı okunamazsa seviye `dogrudan` olur; sessizce ücretliye veya bilinmeyen sağlayıcıya geçilmez.
4. **Duygusal/kriz konuşması bölünmez.** Hakem bu sınıfta her zaman `dogrudan` döner.
5. **Hassas veri rotası sınırlıdır.** Sınırlı desen taraması tetiklenince doğrulanmış sağlayıcı seçilir; yerel ana sohbetin tek kullanımlık veri onayı varsa tam gövde görünür ve yalnız seçilen sağlayıcıya bir defa gönderilebilir. Sınıflandırma her metni/geçmişi kapsamaz; onay uzaktan/agent doğrudan çağrılarında yoktur. `dogrulanmis_gizli` etiketi kullanıcı tarafından kaynağa dayanarak seçilir, otomatik doğrulanmaz. Şef/çoklu işçi yokken dağıtım sınırı ayrıca uygulanacak.
6. **Basit iş agent'a bölünmez.** PROJE_PLANI hedefi: "Basit işte agent çağrısı yok."
7. **Her orkestra sonlu çalışır.** Toplam süre, token, çağrı bütçesi ve iptal sinyali ortaktır; her iş terminal duruma ulaşır.
8. **Başarı kanıtla raporlanır.** Ember "yaptım" demeden önce işçi sonucu, kullanılan sağlayıcı ve hata durumu kanıtlanır.
9. **İçerik loglanmaz.** Karar ve audit yalnız sinyal adları, seviye, sayaç ve süre taşır; kullanıcı metni ve model çıktısı taşımaz.

## 8. Dilimler

| Dilim | İş | Kabul | Durum |
|---|---|---|---|
| 7B.1 Hakem | `app/hakem.py`: kural tabanlı boyut/rol/paralellik/kota kararı | `tests/test_hakem.py`; kullanıcı metni karara girmez; duygusal ve hassas kuralları testli | KODLANDI, boyut kararı Şef'e bağlı değil |
| 7B.2a Veri sınıfı ve kişisel veri modları (karar mantığı) | `app/veri_politikasi.py`: `blocked/needs_approval/always_allow`, sınıf/mod fail-closed, hassas veri sinyali ve rota ayırımı | `tests/test_veri_politikasi.py`; karar kuralları ve yerel adresin sınıf yükseltmemesi testli | KODLANDI |
| 7B.2b Sağlayıcı kaydı ve uygulama | `apiler.py`: doğrulanan `veri_sinifi`/`kisisel_veri_modu` alanları ve genel mod deposu; `router.py`: `kisisel`/`hassas` bayrağıyla son rota filtresi; `hakem.hassas_veri_var`: sınırlı kullanıcı mesajı deseni taraması; `panel.html`: yerel gizlilik ayarı; `veri_onay.py`: yerel ana sohbet için tam JSON gövdeli, süreli/tek kullanımlık onay; kişisel bağlam sinyali hafıza/agent ve açık profil belgesinden | `tests/test_router.py`, `tests/test_hakem.py`, `tests/test_apiler.py`, `tests/test_arayuz_api.py`, `tests/test_veri_onay.py`; hassas desen, tam gövde eşitliği, tek provider/tek çağrı, iptal, audit, yerel erişim ve ret testleri | KISMİ: temel kayıt, merkezi filtre, ayar UI'si ve yerel tek istek onayı bağlı; kapsamlı PII sınıflandırması ve audit geçmişinin kullanıcıya dönük listesi eksik. Uzak/agent/doğrudan çağrı fail-closed kalır |
| 7B.2c Kota defteri | `app/kota_defteri.py` gerçek LLM HTTP isteklerini, 429 geçmişini ve etkin istekleri sayar; `app/agent_calistir.py` child şemasını Hakem'in kota kararından önce sunmaz | Sayaç gerçek istek başlangıç/HTTP sonucundan beslenir; kaynak ve kalan kota yoksa bütçe `None` kalır, Hakem `dogrudan` döner, handoff başlamaz; gerçek provider quota/slot entegrasyonu bekliyor | KISMİ: gözlem, panel temeli ve fail-closed Hakem bağlantısı var; doğrulanmış sağlayıcı kota kaynağı/yuvası yok |
| 7B.3 Okuma araçlı işçiler | Profilde seçilebilir salt-okunur araçlar (web arama, hafıza arama) | İşçi yalnız seçili `risk="okuma"` aracı çağırır; onay/yazma aracı yine yok | PLANLANDI |
| 7B.4 Şef + Planlayıcı | Hakem kararını uygular; planı katı JSON ile alır; işçileri eşzamanlı çalıştırır; ortak bütçe/iptal | Plan şeması dışı çıktı reddedilir; iptal tüm işçileri durdurur; süre/token bütçesi aşılmaz | PLANLANDI |
| 7B.5 Eleştirmen + birleştirme | İşçi çıktısını denetler, çelişki/kanıtsızlık işaretler, Ember nihai cevabı yazar | Child içindeki talimatlar uygulanmaz; kanıtsız iddia "doğrulanmadı" diye işaretlenir | PLANLANDI |
| 7B.6 Orkestra paneli | Hakem kararı, işçi durumları, sağlayıcı, süre, çağrı sayısı, kota | Kullanıcı neden bu seviyenin seçildiğini ve neye mal olduğunu görür; mod değiştirebilir | PLANLANDI |
| 7B.7 Ölçüm | Gerçek istek örnekleriyle hakem doğruluğu; gecikme ve kota tüketimi | Yanlış seviye oranı ölçülür; eşikler tahminle değil ölçümle ayarlanır | PLANLANDI |
| 7B.8 İsteğe bağlı LLM hakem | Yalnız kural puanı belirsiz bantta (ör. 3-6) ve kota izin verirse ücretsiz modelle ikinci görüş | Kural hakemi her zaman geri dönüş yoludur; LLM hakem hata verirse karar değişmez | PLANLANDI |

Sıra bağımlılığa göredir: 7B.2 kota/bütçe verisi belirsizken 7B.4 paralel çağrı başlatamaz; 7B.3 olmadan işçiler araştırma yapamaz; 7B.4 olmadan genel hakem kararı, plan ve işçi yürütmesi uygulanmaz. Bugünkü dar `agent_calistir` kapısı yalnız bilinmeyen kota nedeniyle handoff'u durdurur.

## 9. Açık kararlar

1. **Hakem kural tabanlı kalsın mı?** Öneri: evet; belirsiz bantta isteğe bağlı LLM hakem (7B.8). Kural hakemi ücretsiz, açıklanabilir ve deterministiktir.
2. **İşçilere web araması açılsın mı?** Öneri: evet, yalnız `risk="okuma"`; yazma/onay araçları kapalı kalır.
3. **Varsayılan paralellik 2 mi 3 mü?** Bugün 2. Artırmak kota ve RAM ölçümünden sonra yapılmalıdır (PROJE_PLANI performans ilkesi).
4. **Eşikler (puan 2/4/6) ve anahtar sözcükler** ilk tahmindir; 7B.7'de gerçek isteklerle ayarlanmalıdır.
5. **Hassas veri gizlilik sınırı:** Genel varsayılan bugün `blocked`; yerel ana sohbet için seçili sağlayıcıya bağlı `needs_approval` akışı tamamlandı. Akış tam JSON gövdeyi, endpoint/model ve maliyet sınıfını gösterir; 120 saniye sonra kapanır, bir sağlayıcıya bir HTTP isteği yollar ve ayar/kimlik bilgisi değişirse onayı geçersiz kılar. Uzak/agent/doğrudan çağrı onay alamaz. `dogrulanmis_gizli` etiketi kaynak doğrulaması gerektirir; Ember sağlayıcı koşullarını kendi başına doğrulamaz. Kişisel sinyal şu an seçili açık/relevant profil belgesi, hafıza içeriği/kullanımı ve agent'ın hafıza devri gibi bilinen yollardan gelir; her kullanıcı metnini, geçmişi ve özel istemi kapsayan sınıflandırıcı henüz yoktur. `hassas_veri_var` yalnız mevcut kullanıcı mesajında sınırlı regex sinyali arar; doğruluk ve yanlış pozitif/negatif oranı ölçülmemiştir. Panelden sağlayıcı/genel modu değiştirmek mümkündür. 7B.2b sınıflandırma sınırları açık kalır; 7B.2c incelemesi kota kaynağı ve kapasite yuvası için fail-closed kararıyla tamamlandı.

## 10. Doğrulama durumu

**30 Kasım 2026 doğrulaması (7B.2c incelemesi sonrası):** İlgili testler `144 passed`; tam paket `619 passed, 41 skipped`; `python -m compileall -q app tests` ve `app/web/arayuz.html` ile `app/web/panel.html` inline JavaScript syntax kontrolleri başarılı; Graphify `2.964 düğüm, 5.346 bağlantı, 155 topluluk`. Atlananlar isteğe bağlı MCP, `cmudict` ve mikrofon bağımlılıklarını ister. Birim testleri gerçek sağlayıcı koşullarını doğrulamaz; bu kopyada etkin sağlayıcı yapılandırması bulunmadığı için gerçek sağlayıcı kota yanıtı ve Windows cihaz kabulü yapılmadı.

**30 Kasım 2026 doğrulaması (kaynak baskısı, Hakem kota kapısı, süreç telemetrisi ve servis başlangıç azaltımı):** İlgili telemetri/agent/Hakem ve yerel API kontrolleri `81 passed`; güncel tam paket `629 passed, 41 skipped`; `python -m compileall -q app tests` başarılı; Graphify `3.006 düğüm, 5.423 bağlantı, 170 topluluk`. Sağlayıcı kotası `None` olduğundan child handoff üretim yolunda doğrudan seviyeye iner. Host idle profilinde kullanılabilir bellek 0,14–0,52 GB aralığında ölçüldü. Süreç belleği ölçümü Windows API'de CLI süreci üzerinde doğrulandı; Ember uygulaması açılış/kullanım profili yapılmadı.

**30 Kasım 2026 doğrulaması (Aşama 1 yaşam döngüsü ve HTTP reddetme gövdesi):** İlgili sunucu testleri `34 passed`; tam paket `634 passed, 41 skipped`; `compileall` ve inline JavaScript kontrolleri başarılı; Graphify `3.014 düğüm, 5.435 bağlantı, 159 topluluk`. Reddedilen küçük ses ve yetkisiz ses gövdeleri içerik olarak saklanmadan tüketilir; host kotası bilinmiyor ve Hakem doğrudan seviyede fail-closed kalır. Güncel host boşta profili RAM %96 / kullanılabilir bellek 0,13–0,15 GB; Ember uygulama profili düşük bellek nedeniyle çalıştırılmadı.

**1 Aralık 2026 doğrulaması (Aşama 1 yerel telemetri ve profil istemcisi):** İlgili telemetri testleri `25 passed`, sunucu testleri `36 passed`; tam paket `641 passed, 41 skipped`; `compileall` başarılı; Graphify `3.041 düğüm, 5.484 bağlantı, 169 topluluk`. `--ember` yalnız loopback'tan çalışan uygulamayı örnekler; uygulama kapalıysa ölçüm üretmez. Sağlayıcıdan doğrulanmış kota/yuva kapasitesi hâlâ yok; `kota_butcesi=None` iken Hakem paralel devri doğrudana indirir.

**1 Aralık 2026 en yeni host tekrarı:** `--profile idle --samples 3 --interval 5` sistem ölçümü RAM %93–94, kullanılabilir RAM 0,22–0,23 GB ve iki geçerli CPU örneğinde %22–23,5 verdi. Loopback sağlık portu bağlantıyı reddetti; uygulama ölçümü yok. 0,5 GB / %90 eşiklerinde paralellik güvenli biçimde açılmaz; kota bilinmiyor ve Hakem doğrudan seviyede kalır.
