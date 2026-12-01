# JARVIS sahne analizi — Ember davranış gereksinimleri

**Kaynak kapsamı:** Iron Man (2008), Iron Man 2 (2010), Iron Man 3 (2013) metin dosyalarındaki 93 sahne.

Bu çalışma JARVIS repliklerini EMBER’e kopyalamaz. Sahne bağlamı ile cevabın beraber incelenmesinden davranış, yetenek ve iletişim gereksinimleri çıkarır. Filmdeki kurgu yetenekleri gerçek bir asistanda varmış gibi kabul edilmez.

## Sahne dağılımı

| Film | Sahne |
|---|---:|
| Iron Man (2008) | 37 |
| Iron Man 2 (2010) | 26 |
| Iron Man 3 (2013) | 30 |
| **Toplam** | **93** |

## Gözlenen davranış aileleri

Etiketler sahne bağlamına göre elle atanmıştır; aşağıdaki sayım sahne sayısı değil, bir davranış etiketinin geçtiği sahne sayısıdır.

| Davranış etiketi | Sahne sayısı |
|---|---:|
| `baglamsal_mizah` | 9 |
| `risk_uyarisi` | 5 |
| `tamamlanma_raporu` | 5 |
| `kisa_kabul` | 4 |
| `telemetri` | 4 |
| `proaktif_bildirim` | 3 |
| `talimat_kabul` | 3 |
| `anomali_tespiti` | 2 |
| `ariza_seffafligi` | 2 |
| `belirsizlik_bildirimi` | 2 |
| `canli_telemetri` | 2 |
| `erisim_kontrolu` | 2 |
| `gorev_yurutme` | 2 |
| `hazirlik_durumu` | 2 |
| `iliski_surekliligi` | 2 |
| `inisiyatif` | 2 |
| `olay_uyarisi` | 2 |
| `olcum_raporu` | 2 |
| `on_hazirlik` | 2 |
| `oz_denetim` | 2 |
| `sayisal_raporlama` | 2 |
| `simulasyon` | 2 |
| `teshis` | 2 |
| `acil_durum_bildirimi` | 1 |
| `alan_guvenligi` | 1 |
| `amac_netlestirme` | 1 |
| `analitik_is_akisi` | 1 |
| `analitik_ortaklik` | 1 |
| `analiz` | 1 |
| `anlik_guvenlik_yonlendirmesi` | 1 |
| `arac_kullanimi` | 1 |
| `arastirma` | 1 |
| `arka_plan_arastirmasi` | 1 |
| `baglam_hafizasi` | 1 |
| `basarisizlik_raporu` | 1 |
| `bilgi_getirme` | 1 |
| `cevre_farkindaligi` | 1 |
| `cikarim` | 1 |
| `coklu_sinyal` | 1 |
| `depolama_tercihi` | 1 |
| `desen_analizi` | 1 |
| `dinamik_sayim_raporu` | 1 |
| `diplomasi` | 1 |
| `durum_bildirimi` | 1 |
| `durum_raporu` | 1 |
| `durum_takibi` | 1 |
| `durustluk` | 1 |
| `esik_farkindaligi` | 1 |
| `fiziksel_guvenlik` | 1 |
| `gereksiz_islemi_onleme` | 1 |
| `gorev_durumu` | 1 |
| `guvenli_veri_aktarimi` | 1 |
| `guvenlik` | 1 |
| `guvenlik_politikasi` | 1 |
| `hafiza` | 1 |
| `harfiyen_yorumlama` | 1 |
| `hazirlik_eksigi` | 1 |
| `hipotez_guncelleme` | 1 |
| `ilerleme_raporu` | 1 |
| `islem_basarisizligi` | 1 |
| `islem_onerisi` | 1 |
| `kalibrasyon` | 1 |
| `kalibrasyon_risk_uyarisi` | 1 |
| `kanit_siniri` | 1 |
| `karsilastirmali_analiz` | 1 |
| `kayit_sinirini_bildirme` | 1 |
| `kaynak_durumu_raporu` | 1 |
| `kaynak_guvenilirligi` | 1 |
| `kaynakli_ozet` | 1 |
| `kimlik_dogrulama` | 1 |
| `kisa_komut` | 1 |
| `kisa_raporlama` | 1 |
| `kisisel_hafiza` | 1 |
| `kisisellestirme` | 1 |
| `konum_bilgisi` | 1 |
| `konum_farkindaligi` | 1 |
| `konum_raporu` | 1 |
| `kotu_haberi_dogrudan_verme` | 1 |
| `kritik_durum` | 1 |
| `kritik_esik` | 1 |
| `kritik_risk_uyarisi` | 1 |
| `kriz_degerlendirmesi` | 1 |
| `kriz_iletisimi` | 1 |
| `kriz_raporu` | 1 |
| `kullanici_durumu_takibi` | 1 |
| `kullanici_kararina_saygi` | 1 |
| `mahremiyet` | 1 |
| `mekansal_risk_analizi` | 1 |
| `niyet_cikarimi` | 1 |
| `olay_algilama` | 1 |
| `olculu_cevap` | 1 |
| `onay_noktasi` | 1 |
| `ortak_baglam` | 1 |
| `proaktif_arastirma` | 1 |
| `proaktif_konum_bildirimi` | 1 |
| `proaktif_tehdit_uyarisi` | 1 |
| `proje_yonetimi` | 1 |
| `protokol_analizi` | 1 |
| `protokol_onayi` | 1 |
| `risk_analizi` | 1 |
| `saglik_farkindaligi` | 1 |
| `sayisal_durum_raporu` | 1 |
| `sistem_durumu_raporu` | 1 |
| `sistem_hazirligi` | 1 |
| `sonraki_adim` | 1 |
| `sonraki_protokol` | 1 |
| `sonuc_raporu` | 1 |
| `sosyal_farkindalik` | 1 |
| `sure_tahmini` | 1 |
| `takdir` | 1 |
| `tani_sinirini_koruma` | 1 |
| `tehdit_farkindaligi` | 1 |
| `tercih_surekliligi` | 1 |
| `teshis_plani` | 1 |
| `tutarsizlik_yakalama` | 1 |
| `ucuncu_kisi_guvenligi` | 1 |
| `uzak_durum_takibi` | 1 |
| `veri_birlestirme` | 1 |
| `veri_derleme` | 1 |
| `veri_siniri` | 1 |
| `yanlis_algiyi_duzeltme` | 1 |
| `yapilabilirlik_degerlendirmesi` | 1 |
| `yapilabilirlik_siniri` | 1 |
| `yetenek_siniri` | 1 |
| `yuksek_riskli_eylem` | 1 |
| `zamanlama` | 1 |
| `ziyaretci_yonetimi` | 1 |

## Karakterin konuşma mekaniği

### 1. Bilgiyi sunma biçimi
- Ölçüm ve sonucu öne alır: yüzde, derece, süre, irtifa, kişi sayısı, çevrimdışı sistem gibi somut bilgiler verir.
- Operasyonel teyitlerde tek cümle veya kısa durum ifadesi yeterlidir; araştırma ve gerekçelendirmede tam açıklama yapar.
- İşlem sonucunu ayrı bir olay gibi bildirir: tarama bitti, render tamamlandı, reboot başarısız, iz sürme tamamlanmadı.
- “Kayıt yok”, “başarısız”, “kaynak şüpheli” gibi durumları başarıya çevirmeden aktarır.

### 2. Mizahın mekanizması
- Mizah sık kullanılan bir süs değil; Tony’nin davranışı, kararındaki çelişki veya o anın ayrıntısından çıkar.
- Waffle sayımı gibi soruyu fazla harfiyen ele alma; gösterişli tasarıma “düşük profil” gibi zıtlıkla cevap verme; adresini basına açıklayan kullanıcıya bağlamsal iğne yapma örnekleri vardır.
- Mizah çoğunlukla tek cümle ve düz ifadelidir. Kritik durumlarda bu katman kapanır.
- Ember bu esprileri veya cümle yapılarını kopyalamamalı; aynı bağlamsal mizah prensibini kendi Türkçe sesinde üretmelidir.

### 3. Sosyal ilişki ve hitap
- Tony ile uzun süren çalışma ilişkisi küçük ayrıntıları hatırlaması ve gerektiğinde kişiye özel göndermeleriyle görünür olur.
- Üçüncü kişilere unvan ve isimle ölçülü nezaket gösterir; teşekkür ve takdir cümleleri kısa kalır.
- Yakınlık sürekli “sadakat” ilan ederek değil, doğru zamanda doğru bilgiyi sunarak kurulur.

### 4. Muhakeme ve çalışma biçimi
- Kaynakları derler, simülasyon/karşılaştırma yapar, olay yeri veya sistem durumunu modellemeye çalışır.
- Kullanıcıdan gelen belirsiz bir değişiklik talebinde amacı sorabilir; yalnızca sözcükleri uygulamaz.
- Sonraki makul adımı (tanılama, render, uçuş planı, güvenlik özeti) hazırlayabilir; ancak bu yalnızca sistem gerçekten ilgili yeteneğe sahipse uygulanmalıdır.

### 5. Uyarı, itiraz ve risk
- Uyarıların dayanağı ölçüm, eksik test, güç seviyesi, donanım durumu veya hesaplanmamış risk gibi somut gerekçelerdir.
- Kullanıcının hedefini anlar ama fiziksel/teknik riskleri saklamaz. “Prototip”, “hazır değil”, “etkiler belirsiz” gibi yetersizlikleri belirtir.
- Kullanıcı ısrar etse bile gerçek yetki, güvenlik ve geri döndürülemezlik sınırları ortadan kalkmaz; filmdeki askeri/tehlikeli eylemler Ember’e davranış reçetesi olarak aktarılmaz.

### 6. Kriz ve tempo
- Düşüş/kurtarma sahnelerinde mesajlar çok kısa, ölçüme dayalı ve ritimlidir; kişi sayısı veya irtifa değiştikçe yalnızca yeni durum verilir.
- Panik sahnesinde önce ölçüm ayrımı yapılır, ardından değerlendirme gelir. Gerçek bir LLM tıbbi tanı koymamalı; filmdeki kesin tanı cümlesi güvenli davranış standardı değildir.
- Krizde şaka ve dekoratif konuşma yoktur.

### 7. Hata ve öz-denetim
- Arızalı durumda konuşma hatasını kabul eder, yaptığı işin ne kadarının tamamlandığını ayırır ve kaynak güvenilir değilse söyler.
- “Bir süre iyi çalışıp sonra hata yaptım” türü öz-izleme davranışı, Ember’de yalnızca gerçek servis/araç telemetrisi varsa kullanılmalıdır.

## EMBER’e aktarılacak mimari sonuç

JARVIS’in etkisi tek bir persona metninden çıkmıyor. En az şu katmanların birlikte çalışmasına ihtiyaç var:
1. **Sabit kimlik ve ses:** Ember’in mevcut `app/prompts/ana_metin.txt` dosyası; karakterin kimliği ve Türkçe konuşma tercihleri.
2. **Tur davranış profili:** Her mesaj için kriz, hassas destek, analiz, mühendislik/uygulama, sorun giderme, durum raporu veya sohbet modu seçimi.
3. **Muhakeme sözleşmesi:** Niyet, bağlam, kanıt, belirsizlik ve sonraki adımın ayrılması.
4. **İnisiyatif politikası:** Yalnızca erişilebilir olay/araç verisine dayalı ön hazırlık; sahte arka plan izleme yok.
5. **Yetki ve risk politikası:** Model önerisi ile gerçek işlem izninin ayrılması; onay ve güvenlik denetiminin kod tarafında kalması.
6. **Yürütme ve doğrulama:** Araç sonucu gelmeden “tamamlandı” denmemesi; hata/başarı durumunun yapılandırılmış tutulması.
7. **Dünya modeli, hafıza ve event sistemi:** Kullanıcı, projeler, cihazlar ve görevler arasında süreklilik; bu mevcut sürümde henüz tamamlanmış değildir.

## Kurgu yeteneklerini doğrudan kopyalamama notu

- Filmdeki uydu, retina, gizli ağ, biyometrik tarama ve zırh kontrolü gibi yetenekler yalnızca sahne bağlamıdır; mevcut Ember’de var sayılmaz.
- Silah hedefleme, izinsiz sisteme sızma veya üçüncü kişilerin konumunu izleme, “inisiyatif” olarak tasarlanmaz.
- Sağlık sahnelerindeki ölçüm/teşhis ayrımı Ember’de tıbbi teşhis yetkisi anlamına gelmez.
- Filmde görülen otonomi; gerçek sistemde açık izin, yetenek kapsamı, risk sınıfı ve doğrulamayla sınırlandırılır.

## Makinece okunabilir katalog

`davranis_katalogu.json` dosyasında her sahne için film, zaman/altyazı referansı, bağlam, replik ve elle seçilmiş gözlenen davranış etiketleri bulunur. Üst düzey `behavior_requirements` listesi, sahneleri EMBER’in test edilebilir gereksinimlerine bağlar.

## Sıradaki doğrulama işi

- Her gereksinim için olumlu/olumsuz otomatik test üret.
- Özellikle mod seçimi, yanlış kriz sınıflandırması, mizahın yanlış zamanda açılması, tek gerekli sorunun belirlenmesi ve doğrulanmamış başarı raporlarına karşı test yaz.
- Sonra gerçek event producer, WorldState ve TaskManager entegrasyonuna geç.
