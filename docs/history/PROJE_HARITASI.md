# EMBER proje haritası (25 Kasım 2026)

Tek bakışta: ne var, ne çalışıyor, ne park edildi, ne arşive gitti. Ayrıntılı aşama planı: `proje_dosyalari/02-teknik-plan.md`.

## Akış

```
Kullanıcı (pencere: arayuz.html)
   │  POST /sor
   ▼
ember_arayuz.pyw ──────────────► ember_depo.py (SQLite: görev, hatırlatıcı, işlem kaydı)
   │ cevapla()
   ▼
router.py ── sınıf (sohbet/kod/duygusal) ── combo.py (yedekleme sırası) ── apiler.py (anahtar: Windows kasası)
   │            │
   │            └─ araç gerekiyorsa ──► araclar/  (web_ara, web_oku, beceri_oku, MCP)
   ▼
kontrol.py (kural denetimi) ──► ingilizce_norm.py / en2tr_phonetic.py (Türkçe okunuş) ──► ember_sesli.py (EMA ses)
```

Kişilik: `ana_metin.txt` + `profil.txt` + `ember.durum_metni()` (saat/vakit). Hepsi her çağrıda sistem istemine girer.

## Dosyalar

| Grup | Dosyalar | Durum |
|---|---|---|
| Çekirdek | `ember.py`, `router.py`, `apiler.py`, `combo.py`, `kontrol.py` | Çalışıyor, testli |
| Arayüz | `ember_arayuz.pyw`, `arayuz.html`, `panel.html`, `gorevler.html` | Çalışıyor |
| **Araç katmanı (yeni)** | `araclar/` (`kayit`, `web`, `beceri`, `mcp_istemci`, `dongu`), `beceriler/`, `ARAC_KUR.bat`, `requirements-araclar.txt` | Sahte sağlayıcı ve gerçek MCP sunucusuyla testli; **Windows'ta ve gerçek Groq ile denenmedi** |
| Ses çıkışı | `ember_sesli.py`, `en2tr_phonetic.py`, `ingilizce_norm.py`, `data/*50k.txt`, `data/duzeltmeler.txt` | Kod testli; EMA'nın gerçek hoparlörde çalışması Windows'ta doğrulanmadı |
| Veri | `ember_depo.py`, `data/ember_asistan.db` | Çalışıyor; hatırlatıcı bildirimi yok |
| Güvenli uzak erişim | `ngrok_*.py`, `NGROK_*.bat`, `docs/NGROK_GUVENLIGI.md` | Kurulu, Windows'ta senin denemen bekliyor |
| Park edildi (kod duruyor, kapalı) | `ember_uyanici.py`, `uyan_akis.py`, `ad_bul.py`, `mikrofon_testi.py`, `uyanici_tani.py`, `UYANICI*.bat`, `MIKROFON_*.bat` | Mikrofon kararı: en sona |
| Deneysel (ana uygulamaya bağlı değil) | `hafiza_pilot/`, `HAFIZA_PILOT_KUR.bat`, `GRAPHIFY_KUR.bat` | Henüz çalıştırılmadı |
| Kurulum | `KURULUM.bat` (içinde `KUR.bat`), `GUVENLI_GUNCELLE.bat`, `ARAC_KUR.bat`, `ARAC_DURUM.bat`, `PYTHON_SURUM_KONTROL.bat`, `EMBER.bat` | Python 3.13 gerekir (3.15 olmaz) |
| Testler | `test_*.py`, `conftest.py`, `pytest.ini` | 271 geçti, 23 atlandı (mikrofon kapalı) |
| Belgeler | `README.md`, `docs/ARAC_KATMANI.md`, `docs/PROJE_HARITASI.md`, `docs/NGROK_GUVENLIGI.md`, `docs/GRAPHIFY_VE_HAFIZA.md`, `docs/SES_KURULUMU.md`, `docs/MIKROFON_KONTROL.md`, `docs/GOREV_HATIRLATICI_VERI_KATMANI.md`, `docs/EMBER_KAPSAMLI_YOL_HARITASI.md` (yetenek kataloğu, durum kısmı eski) | Güncel |
| `_arsiv/` (TEMIZLIK.bat taşır) | `yama_son.py`, `NGROK_DURDUR.bat` (hiçbir şey yapmıyordu), eski sürüm notları, `DEGISIKLIKLER.md`, `docs/PAKET_V5/V7_NOTLARI.md`, `ILK_DUZENLEMELER.md`, `PYTHON_SURUMU_DUZELTME.md`, `jarvis_replikleri_arsivi.md` | Silinmedi, taşındı |

Pakete asla girmemesi gerekenler (zaten `.gitignore`'da): `.venv/`, `__pycache__/`, `data/apiler.json`, `data/ngrok_erisim.txt`,
`data/ngrok_ember.yml`, `data/*.db`, `data/*.log`, `profil.txt`, `hata_durumu.json`, `data/mcp.json`.

## Bilinen açıklar (önem sırasıyla)

1. **Paylaşılan zip'te sır vardı.** `data/ngrok_erisim.txt` (ngrok parolası), `ngrok_ember.yml` ve `profil.txt` zip'in içindeydi.
   Zip'i bir yere yüklediysen `NGROK_YENILE.bat` ile parolayı yenile; zip'i kimseyle paylaşma. (Groq anahtarı zip'te değildi, Windows kasasında.)
2. **İstem boyutu:** ana metin yaklaşık 3,6 bin token + profil + durum. Groq ücretsiz katmanda dakikada 8 bin token olduğu için
   dakikada yaklaşık iki mesaj. İkinci bir API (OpenRouter ya da Google AI Studio) ya da sohbet için kısa metin gerekir.
3. **Hafıza yok:** `profil.txt` sabit; konuşmalardan öğrenen hafıza bağlı değil (Cognee pilotu denenmedi).
4. **Hatırlatıcı yalnızca kaydediyor,** zamanı gelince bildirim vermiyor.
5. **Karakter belgeleri çelişiyor:** `04-ember-karakter.md` "sen" kipi diyordu, gerçek `ana_metin.txt` "siz" kipi kullanıyor. Gerçek olan `ana_metin.txt`.
6. **Windows doğrulamaları bekliyor:** EMA hoparlör, Credential Manager, ngrok, araç katmanı.
