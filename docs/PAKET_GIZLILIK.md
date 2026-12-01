# EMBER kişisel paket ve paylaşım sınırı

Bu depo iki farklı çıktı türüne sahiptir. Birbirinin yerine kullanılmazlar.

## Kişisel çalışma paketi

Bu kullanıcıya verilen arşivdir. `app/kullanici/profil/*.md` içindeki kişisel profil belgelerini kasıtlı olarak içerir; böylece Ember'ın kullanıcıyı tanıma bağlamı taşınır.

Bu arşiv:
- Herkese açık Git deposuna yüklenmemeli.
- Başka bir kişiye gönderilmemeli.
- Ekran görüntüsü, hata raporu veya Graphify çıktısına profil içeriği eklenmeden önce gözden geçirilmeli.
- API anahtarı, parola, özel erişim kimliği, SQLite veritabanı, log, `.env` veya cihaz yapılandırması içermemeli.

## Genel dağıtım / paylaşım paketi

Genel sürüm hazırlanırken `app/kullanici/profil/*.md` tamamen çıkarılmalıdır. `app/kullanici/profil_index.json` yalnızca şema ve belge adlarını tutar; yine de kişisel dosyalar çıkarıldıktan sonra profil özelliği `requires_setup` / eksik profil olarak raporlanır. Kullanıcı kendi profilini yerel olarak doldurur.

Genel paket ayrıca bütün gizli yapılandırmaları, kullanıcı veritabanlarını, logları, hata durumlarını, kimlik bilgilerini, uzak erişim yapılandırmasını ve yerel pilot verilerini dışarıda tutmalıdır.

## Tek doğruluk kaynakları

- Hangi profil belgesinin ne zaman yüklendiği: `app/kullanici/profil_index.json`.
- Profil dosyalarını güvenli biçimde seçen kod: `app/kullanici/profil_yoneticisi.py`.
- Profilin LLM istemine eklenmesi: `app/prompts/builder.py`.
- Kişisel profilin Git/Graphify dışına alınması: `.gitignore` ve `.graphifyignore`.
- Paket içeriği ve mimari bağımlılıklar: `map.md`.
