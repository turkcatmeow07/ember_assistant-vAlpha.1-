# -*- coding: utf-8 -*-
"""
EMBER yönlendirici (router).

  1. Mesajı sağlayıcı rotası için "sohbet", "kod" ya da "duygusal" olarak sınıflar.
  1a. Ayrı davranış motoru, her tur için çalışma modunu seçer; ana persona metnini değiştirmez.
  2. Sınıfın rotasındaki sağlayıcıları sırayla dener (akışlı; ilk parça gelmeden hata olursa sıradakine geçer).
     429'da Retry-After 20 sn'yi aşmıyorsa aynı sağlayıcıda bir kez bekleyip yeniden dener (eski davranış),
     aşıyorsa sağlayıcıyı soğutup sıradakine geçer.
  3. akis_denetimli: kısa cevapları tamamen tamponlar, kontrol.py'den geçirir, kural ihlali varsa bir kez
     ihlali bildirerek yeniden sorar. Uzun cevaplar (350 karakter üstü) akmaya devam eder, denetlenmez.
     Kod cevapları tam tamponlanır ve eval/exec için denetlenir.

Kullanım (llm_akis yerine):  for parca in router.akis_denetimli(mesaj, onceki, dur=dur): ...
Son cevabı kimin verdiği: router.SON  ({"sinif", "saglayici", "model", "denetim",
"davranis_modu", "davranis_derinligi", "mizah_izinli", "inisiyatif"})

Ayar: apiler.py (data/apiler.json). API'ler arayüzden sınırsız eklenir/çıkarılır; en az biri aktif kalır.
Sıra önceliktir. "sohbet" kapsamlı (küçük/yedek) API'ler kod ve duygusal konularda yalnızca başka API yoksa kullanılır.
Combo (combo.py): bir sınıf bir combo'ya bağlıysa sırayı combo üretir (fallback / round_robin / weighted, iç içe olabilir);
bağlı değilse ya da combo'dan kullanılabilir API çıkmazsa yukarıdaki eski sıra geçerlidir.
Soğutma: 429 Retry-After kadar, 404 on dakika, 5xx ve bağlantı hatası kısa (GECICI_SOGUMA); 401/403'te yok.
Herkes soğuksa kısa süreli (5xx/bağlantı) soğutmalar yok sayılıp bir kez daha denenir: internet geri geldiyse beklemesin.
Günlük: router.GUNLUK, her model çağrısı için hangi API'lerin denendiği, sonucu ve süresi (mesaj metni tutulmaz).
Veri politikası (veri_politikasi.py): çağıran kisisel=True ya da hassas=True derse rota süzülür; yalnız "izinli"
sağlayıcılar denenir. Hassas içerik için kart/IBAN/anahtar/parola sinyali router kapısında otomatik taranır.
"onay_gerekli" rota, yalnız ana yerel sohbet callback'i varsa tam istek önizlemesiyle tek sağlayıcıya/tek çağrıya
onay sunabilir; diğer çağrılar kapalı kalır ve onaylı gönderim hata verirse yedek/fallback yapılmaz.
Çağıranları bağlama (7B.2b): akis_denetimli sistem istemini kendisi kuruyorsa ve istem relevant/explicit profil belgesi
taşıyorsa turu kişisel işaretler ("always" belgeleri sayılmaz). bellek_ara gibi kişisel veri taşıyan araçlar, kişisel
veriye izinli olmayan sağlayıcıya hiç sunulmaz ve çalıştırılmaz; kişisel bayrak ya da kişisel araç kullanıldıysa
SON["kisisel_veri"] True olur (arayüz bunu konuşma geçmişi için leke sayar).
Kural denetimini kapatmak için: EMBER_DENETIM=0
"""
import collections
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path

import apiler
import combo
import ember
import hakem
import kontrol
import veri_politikasi
import kota_defteri

try:                    # araç katmanı isteğe bağlıdır; paket ya da bağımlılık yoksa EMBER eskisi gibi çalışır
    import araclar
except Exception:       # noqa: BLE001
    araclar = None

# Eski adlar: saat yazısı artık ember.py'de (istem oradan kuruluyor)
sayi_yazi = ember.sayi_yazi
saat_yazisi = ember.saat_yazisi

KOD = re.compile(r"\b(kod|python|script|program|fonksiyon|html|css|javascript|sql|bug|hata ver|derle|değişken)\w*", re.I)
AGIR = re.compile(
    r"anlamı yok|boşluk|umutsuz|yaşamak ist|ölmek|intihar|kendime zarar|panik|nefes alam|korkuyorum|"
    r"yorgun|overthink|kafam (?:çok )?(?:karış|dolu)",
    re.I,
)

GECICI_SOGUMA = 20   # sn: 5xx / bağlantı hatası sonrası. Ölü sağlayıcı her mesajda zaman aşımı bekletmesin
SOGUMA = {}   # sağlayıcı adı -> tekrar kullanılabileceği an
SOGUMA_NEDEN = {}   # sağlayıcı adı -> "limit" | "model" | "gecici"
GUNLUK = collections.deque(maxlen=100)   # son model çağrıları (yalnızca üst veri; mesaj metni yok)
SON = {}      # son cevabı kimin verdiği
DURUM = {}    # API kimliği -> son denemenin sonucu {"tamam": bool, "kod": int, "ayrinti": str, "t": zaman}


def _istem_kisisel_sifirla():
    fn = getattr(ember, "son_istemi_sifirla", None)
    if callable(fn):
        fn()


def _istem_kisisel_mi():
    """Az önce kurulan sistem istemi relevant/explicit profil belgesi taşıyor mu? (ember.son_istem_kisisel)"""
    fn = getattr(ember, "son_istem_kisisel", None)
    return bool(fn()) if callable(fn) else False


def _kisisel_arac_sifirla():
    if araclar is not None:
        try:
            araclar.kayit.kisisel_sifirla()
        except Exception:       # noqa: BLE001 - iz tutma sohbeti düşürmez
            pass


def _kisisel_arac_kullanildi():
    """Bu turda kişisel veri taşıyan bir araç (bellek_ara) çalıştı mı? İz okunamazsa fail-closed: evet."""
    if araclar is None:
        return False
    try:
        return bool(araclar.kayit.kisisel_kullanildi())
    except Exception:           # noqa: BLE001
        return True


def _kisisel_arac_izni(saglayici, cfg):
    """Bu sağlayıcıya kişisel veri taşıyan araç sonuçları gidebilir mi? Yalnız "izinli"; "onay_gerekli" da hayırdır
    (veri gönderim onayı araç yetkisi oluşturmaz) ve hata fail-closed hayırdır."""
    try:
        karar = veri_politikasi.karar_ver(
            saglayici, kisisel=True,
            varsayilan_mod=cfg.get("kisisel_veri_modu", veri_politikasi.VARSAYILAN_MOD))
    except Exception:           # noqa: BLE001
        return False
    return karar.sonuc == veri_politikasi.IZINLI


def _core():
    """Yeni çekirdek kullanılamazsa mevcut sohbet hattı çalışmaya devam eder."""
    try:
        from cekirdek import CORE
        return CORE
    except Exception:  # noqa: BLE001 - çekirdek gözlem katmanıdır, router bağımlılık kilidi değildir
        return None


def _core_provider_event(basarili, saglayici, model, kod, gecen_ms):
    core = _core()
    if core is None:
        return
    try:
        if basarili:
            core.provider_succeeded(provider=saglayici, model=model, elapsed_ms=gecen_ms)
        else:
            core.provider_failed(provider=saglayici, model=model, error_code=kod, elapsed_ms=gecen_ms)
    except Exception:  # noqa: BLE001
        pass


def _kota_istegi_baslat(s):
    """Sağlayıcı kimliğini saklamadan gerçek model isteği için sayaç aç."""
    return kota_defteri.istek_baslat(s.get("id") or s.get("ad") or s.get("adres"), s.get("ad"))


class RouterHatasi(Exception):
    def __init__(self, kod, ayrinti="", bekle=None):
        super().__init__(f"HTTP {kod} {ayrinti}".strip() if kod else ayrinti)
        self.kod = kod
        self.ayrinti = ayrinti
        self.bekle = bekle


def yapilandirma():
    return apiler.router_ayari()


def siniflandir(mesaj):
    if AGIR.search(mesaj):          # önce ağır konu: güvenlik yazıdan önce gelir
        return "duygusal"
    if KOD.search(mesaj):
        return "kod"
    return "sohbet"


def _bekleme(h, govde):
    try:
        return float(h.headers.get("retry-after"))
    except (TypeError, ValueError):
        pass
    m = re.search(r"try again in\s*(?:(\d+)m)?\s*([\d.]+)\s*(ms|s)\b", govde)
    if not m:
        return None
    return float(m.group(2)) / (1000 if m.group(3) == "ms" else 1) + 60 * int(m.group(1) or 0)


def _bekle(sn, dur):
    bitis = time.time() + sn
    while time.time() < bitis:
        if dur is not None and dur.is_set():
            return False
        time.sleep(0.1)
    return True


def _basliklar(s):
    b = {"Content-Type": "application/json", "User-Agent": "ember/0.1"}
    anahtar = apiler.anahtar_al(s)
    if anahtar:
        b["Authorization"] = "Bearer " + anahtar
    return b


def _post_json(s, govde):
    """Akışsız tek istek. Hata eşlemesi _akit ile aynı: RouterHatasi(kod, ayrinti, bekle)."""
    istek = urllib.request.Request(s["adres"], data=json.dumps(govde).encode("utf-8"),
                                   method="POST", headers=_basliklar(s))
    kota_izi = _kota_istegi_baslat(s)
    http_status = 0
    try:
        with urllib.request.urlopen(istek, timeout=60) as yanit:
            http_status = getattr(yanit, "status", 200)
            return json.loads(yanit.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as h:
        http_status = h.code
        try:
            tam = h.read().decode("utf-8", errors="replace")
        except Exception:
            tam = ""
        raise RouterHatasi(h.code, tam[:300], _bekleme(h, tam) if h.code == 429 else None)
    except (urllib.error.URLError, OSError) as e:
        raise RouterHatasi(0, f"bağlantı hatası: {e}")
    except ValueError as e:
        raise RouterHatasi(0, f"cevap okunamadı: {e}")
    finally:
        kota_defteri.istek_bitir(kota_izi, http_status)


def _istek_zaman_asimi(dur):
    """Agent görevlerinin kendi süresini kullan; normal sohbet varsayılan 60 sn kalır."""
    deadline = getattr(dur, "deadline", None)
    if deadline is None:
        return 60
    return max(0.1, min(60, deadline - time.monotonic()))


def _akit_arac(s, sistem, onceki, mesaj, max_token, dur, *, arac_semasi=None,
               arac_yurut=None, arac_istem=None, arac_adim_siniri=3, kisisel_izinli=True):
    """Araçlı yol: model araç çağırabilir (web, beceri, MCP). Cevap tek parça gelir. Hata olursa
    RouterHatasi fırlar ve akis() aynı sağlayıcı sırasıyla araçsız yola düşer.
    kisisel_izinli=False: bu sağlayıcı kişisel veriye izinli değil; varsayılan araç şemasında kişisel veri taşıyan
    araçlar (bellek_ara) sunulmaz ve çalıştırılmaz."""
    ek = {} if kisisel_izinli else {"kisisel_izinli": False}
    if arac_semasi is None and ek and not araclar.hazirla(**ek):
        # Kişisel araçlar çıktı ve sunulacak başka araç kalmadı: araçsız (akışlı) yol
        yield from _akit(s, sistem, onceki, mesaj, max_token, dur)
        return
    govde = {
        "model": s["model"],
        "messages": [{"role": "system", "content":
                      (arac_istem if arac_semasi is not None else araclar.istem_eki(**ek))
                      + "\n\n" + sistem}] + onceki
                    + [{"role": "user", "content": mesaj}],
        "temperature": 0.7,
        s.get("token_alani", "max_completion_tokens"): max(max_token, 800),   # araç turlarında düşünme payı
    }
    govde.update(s.get("ek", {}))
    gonder = lambda g: _post_json(s, g)
    if arac_semasi is None:
        metin = araclar.tur(gonder, govde, **ek)
    else:
        metin = araclar.tur(gonder, govde, adim_siniri=arac_adim_siniri,
                            sema=arac_semasi, calistir_fn=arac_yurut, iptal_olayi=dur)
    if dur is not None and dur.is_set():
        return
    if metin:
        yield metin


def _akis_istek_govdesi(s, sistem, onceki, mesaj, max_token):
    """Akışlı sohbet çağrısının ağ isteği gövdesi; onay önizlemesiyle aynıdır."""
    govde = {
        "model": s["model"],
        "messages": [{"role": "system", "content": sistem}] + onceki + [{"role": "user", "content": mesaj}],
        "temperature": 0.7,
        s.get("token_alani", "max_completion_tokens"): max_token,
        "stream": True,
    }
    govde.update(s.get("ek", {}))
    return govde


def _istek_parmakizi(s):
    """Açık onay beklerken sağlayıcı adresi/modeli/anahtarı değişirse onayı geçersiz kıl."""
    anahtar = apiler.anahtar_al(s)
    bag = {
        "ad": s.get("ad"), "adres": s.get("adres"), "model": s.get("model"),
        "token_alani": s.get("token_alani"), "ek": s.get("ek", {}),
        "aktif": s.get("aktif", True), "maliyet": s.get("maliyet"),
        "veri_sinifi": s.get("veri_sinifi"), "kisisel_veri_modu": s.get("kisisel_veri_modu"),
        "anahtar_sha256": hashlib.sha256(str(anahtar or "").encode("utf-8")).hexdigest(),
    }
    return hashlib.sha256(json.dumps(bag, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def _akit_govde(s, govde, dur):
    """Önceden hazırlanıp onaylanan gövdeyi değiştirmeden tek HTTP isteği yap."""
    basliklar = {"Content-Type": "application/json", "User-Agent": "ember/0.1"}
    anahtar = apiler.anahtar_al(s)
    if anahtar:
        basliklar["Authorization"] = "Bearer " + anahtar
    istek = urllib.request.Request(s["adres"], data=json.dumps(govde).encode("utf-8"),
                                   method="POST", headers=basliklar)
    kota_izi = _kota_istegi_baslat(s)
    http_status = 0
    try:
        try:
            yanit = urllib.request.urlopen(istek, timeout=_istek_zaman_asimi(dur))
        except urllib.error.HTTPError as h:
            http_status = h.code
            try:
                tam = h.read().decode("utf-8", errors="replace")
            except Exception:
                tam = ""
            raise RouterHatasi(h.code, tam[:300], _bekleme(h, tam) if h.code == 429 else None)
        except (urllib.error.URLError, OSError) as e:
            raise RouterHatasi(0, f"bağlantı hatası: {e}")
        http_status = getattr(yanit, "status", 200)
        with yanit:
            for ham in yanit:
                if dur is not None and dur.is_set():
                    return
                satir = ham.decode("utf-8", errors="replace").strip()
                if not satir.startswith("data:"):
                    continue
                veri = satir[5:].strip()
                if veri == "[DONE]":
                    break
                try:
                    delta = json.loads(veri)["choices"][0]["delta"].get("content")
                except (ValueError, KeyError, IndexError, TypeError):
                    continue
                if delta:
                    yield delta
    finally:
        kota_defteri.istek_bitir(kota_izi, http_status)


def _akit(s, sistem, onceki, mesaj, max_token, dur):
    yield from _akit_govde(s, _akis_istek_govdesi(s, sistem, onceki, mesaj, max_token), dur)


def _kullanilabilir(s):
    return bool(apiler.anahtar_al(s)) or bool(s.get("yerel"))


def _soguttu(ad, sn, neden):
    SOGUMA[ad] = time.time() + sn
    SOGUMA_NEDEN[ad] = neden


def gunluk_gorunum(en_cok=50):
    """Arayüz için son çağrılar, en yeni başta."""
    return [dict(k, yol=[dict(a) for a in k["yol"]]) for k in list(GUNLUK)[-en_cok:]][::-1]


GECMIS_MAX_KARAKTER = 7000


def gecmisi_sinirla(onceki, max_karakter=GECMIS_MAX_KARAKTER):
    """En yeni konuşma bağlamını koruyup eski turları sabit bir karakter bütçesinde tutar."""
    try:
        limit = max(0, min(20000, int(max_karakter)))
    except (TypeError, ValueError):
        limit = GECMIS_MAX_KARAKTER
    secilen, kalan = [], limit
    for item in reversed(onceki or []):
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            continue
        icerik = str(item.get("content", ""))
        if not icerik:
            continue
        if len(icerik) > kalan:
            if not secilen and kalan > 80:
                icerik = "[önceki mesaj kısaltıldı]\n" + icerik[-(kalan - 28):]
                secilen.append({"role": item["role"], "content": icerik})
            break
        secilen.append({"role": item["role"], "content": icerik})
        kalan -= len(icerik)
        if kalan <= 0:
            break
    return list(reversed(secilen))


def _model_gecmis_butcesi(saglayici, sistem, mesaj, max_token):
    """Model context metadata'sına göre geçmiş karakter bütçesini ihtiyatlı sınırlar."""
    try:
        baglam = int(saglayici.get("model_meta", {}).get("baglam"))
    except (TypeError, ValueError):
        return GECMIS_MAX_KARAKTER
    # Sistem ve güncel istek için yer, çıktı rezervi ve format overhead'i ayır.
    ayrilan = len(str(sistem or "")) + len(str(mesaj or "")) + max(0, int(max_token or 0)) * 3 + 1000
    return max(0, min(GECMIS_MAX_KARAKTER, baglam * 2 - ayrilan))


def _arac_uygun(mesaj, sinif):
    """Duygusal konuşmada araç yok: ağır bir an arama sonucuyla bölünmez."""
    if araclar is None or sinif == "duygusal":
        return False
    try:
        return bool(araclar.uygun_mu(mesaj))
    except Exception:       # noqa: BLE001 - araç katmanı hiçbir zaman sohbeti düşürmez
        return False


def akis(mesaj, onceki, sistem=None, dur=None, sinif=None, max_token=None, arac=None,
         model_policy="inherit", arac_semasi=None, arac_yurut=None, arac_istem=None,
         arac_adim_siniri=3, kisisel=False, hassas=False, veri_onayla=None,
         veri_onay_sonuc=None):
    """Cevabı parça parça verir. Hiçbir sağlayıcı cevap veremezse RouterHatasi atar.
    Araç gerekiyorsa önce araçlı yol denenir; açılamazsa (sağlayıcı araç desteklemiyor, hata) araçsız yola düşer."""
    sinif = sinif or siniflandir(mesaj)
    if arac is None:
        arac = _arac_uygun(mesaj, sinif)
    if arac:
        geldi = False
        try:
            for parca in _akis_ic(mesaj, onceki, sistem, dur, sinif, max_token, True, model_policy,
                                  arac_semasi, arac_yurut, arac_istem, arac_adim_siniri,
                                  kisisel, hassas, veri_onayla, veri_onay_sonuc):
                geldi = True
                yield parca
            return
        except RouterHatasi:
            if geldi:
                raise
    yield from _akis_ic(mesaj, onceki, sistem, dur, sinif, max_token, False, model_policy,
                        arac_semasi, arac_yurut, arac_istem, arac_adim_siniri, kisisel, hassas,
                        veri_onayla, veri_onay_sonuc)


def _akis_ic(mesaj, onceki, sistem=None, dur=None, sinif=None, max_token=None, arac=False,
             model_policy="inherit", arac_semasi=None, arac_yurut=None, arac_istem=None,
             arac_adim_siniri=3, kisisel=False, hassas=False, veri_onayla=None,
             veri_onay_sonuc=None):
    if not isinstance(kisisel, bool) or not isinstance(hassas, bool):
        raise ValueError("kisisel ve hassas bool olmalı")      # None/"evet" sessizce süzgeci atlamasın
    # Tek merkezî son kapı: sohbet, ses ve agent doğrudan akis() çağırsa da hassas desenleri
    # sağlayıcı rotası seçilmeden önce belirle. Yardımcı hata verirse çağrı hata ile durur.
    hassas = hassas or hakem.hassas_veri_var(mesaj)
    if not arac:
        uretici = _akit
    elif arac_semasi is None:
        # Kişisel veriye izinli olmayan sağlayıcıya kişisel veri taşıyan araçlar (bellek_ara) sunulmaz.
        # cfg aşağıda atanır; lambda sağlayıcı denenirken çalışır. Bu kapı, rota süzgecinden ayrı ve ek bir korumadır.
        uretici = lambda s, *args: _akit_arac(
            s, *args, **({} if _kisisel_arac_izni(s, cfg) else {"kisisel_izinli": False}))
    else:
        uretici = lambda *args: _akit_arac(
            *args, arac_semasi=arac_semasi, arac_yurut=arac_yurut,
            arac_istem=arac_istem or "", arac_adim_siniri=arac_adim_siniri,
        )
    cfg = yapilandirma()
    sinif = sinif or siniflandir(mesaj)
    if not isinstance(model_policy, str) or model_policy not in {"inherit", "free_first", "free_only"}:
        raise ValueError("bilinmeyen model politikası")
    sistem = sistem or ember.sistem_metni(mesaj=mesaj, sinif=sinif)
    # Groq dakikalık token sınırına istenen max token da yazılır; sesli sohbet cevapları kısa olduğu için düşük tutulur.
    max_token = max_token or {"kod": 1500, "duygusal": 500}.get(sinif, 400)
    try:
        rota, combo_adi = combo.rota(sinif, cfg)
    except Exception:               # combo dosyası ne olursa olsun asistan susmasın
        rota, combo_adi = None, None
    yalniz_ucretsiz = combo_adi == combo.OTOMATIK_UCRETSIZ_YALNIZCA_AD
    if not rota and not yalniz_ucretsiz:
        rota = [a for a in cfg["rotalar"].get(sinif, cfg["rotalar"].get("sohbet", [])) if a in cfg["saglayicilar"]]
    if not rota and not yalniz_ucretsiz:  # kapsam kuralı kimseyi bırakmadıysa eldeki her API denenir: API varsa çalışmalı
        rota = list(cfg["saglayicilar"])
    if model_policy == "free_only":
        # Agent görevi için ücret politikası ana sohbet sınıf rotasından daha kısıtlayıcı olabilir.
        rota = [a for a in rota if cfg["saglayicilar"][a].get("maliyet") == "free"]
        yalniz_ucretsiz = True
        combo_adi = "Agent: yalnız ücretsiz modeller"
    elif model_policy == "free_first":
        rota.sort(key=lambda a: 0 if cfg["saglayicilar"][a].get("maliyet") == "free" else 1)
        combo_adi = "Agent: ücretsiz modeller önce"
    if arac:
        # Katalog açıkça tools=False diyorsa bu modeli araçlı istek için deneme.
        # None bilinmeyen demektir; uyum geriye dönük olarak varsayımsız bırakılır.
        rota = [a for a in rota if cfg["saglayicilar"][a].get("model_meta", {}).get("tools") is not False]
    ayrim = None
    if kisisel or hassas:
        # Tüm rota kuralları ve yedeklerden sonra, en son süzgeç: bundan sonra rotaya sağlayıcı eklenmez.
        ayrim = veri_politikasi.rotayi_ayir(
            rota, cfg["saglayicilar"], kisisel=kisisel, hassas=hassas,
            varsayilan_mod=cfg.get("kisisel_veri_modu", veri_politikasi.VARSAYILAN_MOD))
        rota = list(ayrim.izinli)
    kayit = {"t": time.time(), "sinif": sinif, "davranis_modu": SON.get("davranis_modu", "sohbet"),
             "combo": combo_adi or "API sırası", "yol": [], "tamam": False,
             "saglayici": "", "model": "", "ilk_ms": None, "ms": None}
    if ayrim is not None:
        kayit["veri"] = {"kisisel": kisisel, "hassas": hassas,
                         "onay_bekleyen": len(ayrim.onay_gerekli), "engelli": len(ayrim.engelli)}
    t0 = time.time()
    hatalar, kodlar = [], []
    onay_id = None
    onay_govde = None
    onayli_ad = None
    onayli_parmakizi = None
    onay_baslangic = None
    onay_durum = "failed"
    if yalniz_ucretsiz and not rota:
        hatalar.append("yalnız ücretsiz rota için etkin ve free olarak işaretlenmiş model yok")
    if ayrim is not None and not rota and (ayrim.onay_gerekli or ayrim.engelli):
        hatalar.append(f"veri politikası: kişisel görev için izinli API yok ({len(ayrim.onay_gerekli)} onay "
                       f"gerektiriyor, {len(ayrim.engelli)} engelli)")
    try:
        if dur is not None and dur.is_set():
            return
        if ayrim is not None and not rota and ayrim.onay_gerekli:
            adaylar = [ad for ad in ayrim.onay_gerekli
                       if ad in cfg["saglayicilar"] and cfg["saglayicilar"][ad].get("aktif", True)
                       and _kullanilabilir(cfg["saglayicilar"][ad])
                       and SOGUMA.get(ad, 0) <= time.time()]
            if adaylar and not arac and callable(veri_onayla) and callable(veri_onay_sonuc):
                # Yalnız ilk uygun sağlayıcı için tam bir istek önizlemesi sunulur.
                # Ret ya da ağ hatası hiçbir başka sağlayıcıya sessiz fallback açmaz.
                ad = adaylar[0]
                s = cfg["saglayicilar"][ad]
                try:
                    hedef = urlsplit(s.get("adres", ""))
                    if (not isinstance(s.get("adres"), str)
                            or any(ord(c) < 32 or ord(c) == 127 for c in s["adres"])
                            or hedef.scheme not in {"https", "http"} or not hedef.hostname
                            or hedef.username or hedef.password or hedef.query or hedef.fragment):
                        raise ValueError("gizli URL bileşeni")
                except (TypeError, ValueError) as exc:
                    raise RouterHatasi(403, "veri politikası: sağlayıcı adresi güvenli biçimde önizlenemiyor") from exc
                model_onceki = gecmisi_sinirla(onceki, _model_gecmis_butcesi(s, sistem, mesaj, max_token))
                onay_govde = _akis_istek_govdesi(s, sistem, model_onceki, mesaj, max_token)
                try:
                    onay_id = veri_onayla({
                        "provider": str(s.get("ad", ad)), "model": str(onay_govde.get("model", s["model"])),
                        "endpoint": s.get("adres"), "body": onay_govde,
                        "data_kind": "sensitive" if hassas else "personal",
                        "cost_class": s.get("maliyet") if s.get("maliyet") in {"free", "paid"} else "unknown",
                    }, dur)
                except Exception as exc:  # noqa: BLE001 - onay altyapısı hatası gönderimi kapatır
                    raise RouterHatasi(0, "veri politikası: yerel gönderim onayı alınamadı") from exc
                if not isinstance(onay_id, str) or not re.fullmatch(r"[a-f0-9]{32}", onay_id):
                    onay_id = None
                    raise RouterHatasi(403, "veri politikası: kullanıcı onay vermedi")
                onay_baslangic = time.monotonic()
                try:
                    cfg_yeni = yapilandirma()
                    s_yeni = cfg_yeni["saglayicilar"].get(ad)
                    guncel_karar = (veri_politikasi.karar_ver(
                        s_yeni, kisisel=kisisel, hassas=hassas,
                        varsayilan_mod=cfg_yeni.get("kisisel_veri_modu", veri_politikasi.VARSAYILAN_MOD),
                    ) if isinstance(s_yeni, dict) else None)
                    if (s_yeni is None or s_yeni.get("aktif", True) is False
                            or _istek_parmakizi(s_yeni) != _istek_parmakizi(s)
                            or guncel_karar is None or guncel_karar.sonuc == veri_politikasi.ENGELLI
                            or not _kullanilabilir(s_yeni)):
                        raise RouterHatasi(409, "veri politikası: onay sonrası sağlayıcı ayarı değişti")
                    # Önizleme üretildiği anki JSON gövdesi gönderilir; onay sonrası
                    # geçmiş, mesaj veya provider ek alanı yeniden kurup değiştirilmez.
                    cfg = cfg_yeni
                    onayli_ad = ad
                    onayli_parmakizi = _istek_parmakizi(s_yeni)
                    rota = [ad]
                    kayit["onayli_saglayici"] = str(s_yeni.get("ad", ad))
                except RouterHatasi:
                    raise
                except Exception as exc:  # noqa: BLE001 - güncel ayar doğrulanamıyorsa kapat
                    raise RouterHatasi(409, "veri politikası: onay sonrası sağlayıcı doğrulanamadı") from exc
            else:
                raise RouterHatasi(403, "veri politikası: onay gerektiren sağlayıcı için yerel onay kanalı yok")
        for tur in range((1 if onay_id else 2) if rota else 0):
            sicak = [a for a in rota if _kullanilabilir(cfg["saglayicilar"][a]) and SOGUMA.get(a, 0) <= time.time()]
            son_care = not sicak    # herkes soğuksa kısa süreli soğutmalar yok sayılır
            for ad in rota:
                if dur is not None and dur.is_set():
                    return
                s = cfg["saglayicilar"][ad]
                if not _kullanilabilir(s):
                    continue
                gorunen = s.get("ad", ad)
                if SOGUMA.get(ad, 0) > time.time() and not (son_care and SOGUMA_NEDEN.get(ad) == "gecici"):
                    if tur == 0:
                        kayit["yol"].append({"ad": gorunen, "sonuc": "soğuyor", "kod": 0, "ms": 0})
                    continue
                for deneme in range(1 if onay_id else 2):
                    geldi = False
                    ta = time.time()
                    try:
                        cikti_token = max(max_token, 800) if arac else max_token
                        model_onceki = gecmisi_sinirla(
                            onceki, _model_gecmis_butcesi(s, sistem, mesaj, cikti_token))
                        if onay_id:
                            if ad != onayli_ad or _istek_parmakizi(s) != onayli_parmakizi:
                                raise RouterHatasi(409, "veri politikası: onay sonrası sağlayıcı ayarı değişti")
                            parcalar = _akit_govde(s, onay_govde, dur)
                        else:
                            parcalar = uretici(s, sistem, model_onceki, mesaj, max_token, dur)
                        for parca in parcalar:
                            if not geldi:
                                SON.update({"sinif": sinif, "saglayici": gorunen, "model": s["model"]})
                                DURUM[ad] = {"tamam": True, "kod": 200, "ayrinti": "", "t": time.time()}
                                if SOGUMA_NEDEN.get(ad) == "gecici":
                                    SOGUMA.pop(ad, None)
                                    SOGUMA_NEDEN.pop(ad, None)
                                kayit.update(tamam=True, saglayici=gorunen, model=s["model"],
                                             ilk_ms=int((time.time() - t0) * 1000))
                                kayit["yol"].append({"ad": gorunen, "sonuc": "tamam", "kod": 200,
                                                     "ms": int((time.time() - ta) * 1000)})
                            geldi = True
                            yield parca
                        if geldi or (dur is not None and dur.is_set()):
                            if geldi:
                                if onay_id:
                                    onay_durum = "completed"
                                _core_provider_event(True, gorunen, s["model"], 200,
                                                     int((time.time() - ta) * 1000))
                            elif onay_id:
                                onay_durum = "cancelled"
                            return
                        _core_provider_event(False, gorunen, s["model"], 0,
                                             int((time.time() - ta) * 1000))
                        hatalar.append(f"{gorunen}: boş cevap geldi (düşünme token'ı dolmuş olabilir)")
                        DURUM[ad] = {"tamam": False, "kod": 0, "ayrinti": "boş cevap geldi", "t": time.time()}
                        kayit["yol"].append({"ad": gorunen, "sonuc": "boş cevap", "kod": 0,
                                             "ms": int((time.time() - ta) * 1000)})
                        kodlar.append(0)
                        break
                    except RouterHatasi as h:
                        ms = int((time.time() - ta) * 1000)
                        _core_provider_event(False, gorunen, s["model"], h.kod, ms)
                        if geldi:
                            if onay_id:
                                raise RouterHatasi(h.kod, "onaylı sağlayıcı akışı kesildi", h.bekle) from h
                            raise                       # cevap yarıda koptu; başka modelle devam edilmez
                        if (not onay_id and h.kod == 429 and deneme == 0
                                and h.bekle is not None and h.bekle <= 20):
                            kayit["yol"].append({"ad": gorunen, "sonuc": "limit, bekledi", "kod": 429, "ms": ms})
                            if _bekle(h.bekle + 0.5, dur):
                                continue                # aynı sağlayıcıda bir kez daha
                            return
                        hata_metni = (f"{gorunen}: onaylı sağlayıcı hatası (HTTP {h.kod})"
                                      if onay_id else f"{gorunen}: {h}")
                        hatalar.append(hata_metni)
                        kodlar.append(h.kod)
                        kayit["yol"].append({"ad": gorunen, "sonuc": "hata", "kod": h.kod, "ms": ms})
                        ayrinti = "onaylı sağlayıcı hatası" if onay_id else (h.ayrinti or "")[:160]
                        DURUM[ad] = {"tamam": False, "kod": h.kod, "ayrinti": ayrinti, "t": time.time()}
                        if h.kod == 429:
                            _soguttu(ad, h.bekle if h.bekle is not None else 30, "limit")
                        elif h.kod == 404:              # model yok; 401/403'te soğutma yok, anahtar değişince hemen çalışsın
                            _soguttu(ad, 600, "model")
                        elif h.kod == 0 or h.kod >= 500:    # sunucu ya da ağ sorunu: kısa soğut, ölüye tekrar tekrar gitme
                            _soguttu(ad, GECICI_SOGUMA, "gecici")
                        break
            if tur == 0:        # herkes soğuyorsa ve en kısa bekleme kısaysa bir kez bekle
                kalan = [SOGUMA[a] - time.time() for a in rota if SOGUMA.get(a, 0) > time.time()]
                if kalan and min(kalan) <= 12 and not (dur is not None and dur.is_set()):
                    if _bekle(min(kalan) + 0.3, dur):
                        continue
            break
        kod = 401 if 401 in kodlar else (kodlar[-1] if kodlar else 0)
        raise RouterHatasi(kod, " | ".join(hatalar) or "kullanılabilir sağlayıcı yok")
    finally:
        kayit["ms"] = int((time.time() - t0) * 1000)
        GUNLUK.append(kayit)
        if onay_id is not None:
            if dur is not None and dur.is_set() and onay_durum != "completed":
                onay_durum = "cancelled"
            try:
                veri_onay_sonuc(onay_id, onay_durum,
                                int((time.monotonic() - onay_baslangic) * 1000))
            except Exception as exc:  # noqa: BLE001 - audit arızasında sonraki gönderim kapalı kalır
                raise RouterHatasi(0, "veri politikası: gönderim sonucu audit kaydedilemedi") from exc


def akis_denetimli(mesaj, onceki, sistem=None, dur=None, max_token=None, esik=350, arac=None, kanal="text",
                   kisisel=False, hassas=False, veri_onayla=None, veri_onay_sonuc=None):
    """Tek bir konuşma turunu yürütür ve çekirdeğe yalnızca üst veri yayınlar.

    Kullanıcı metni, model cevabı ve gizli anahtarlar EventBus geçmişine yazılmaz.
    Core erişilemezse önceki davranışla çalışmaya devam eder.
    """
    SON.clear()
    _kisisel_arac_sifirla()
    hassas = hassas or hakem.hassas_veri_var(mesaj)
    # Yalnız verilen bayraklar iletilir; bool olmayan değer akis() içinde reddedilir.
    veri = {ad: d for ad, d in (("kisisel", kisisel), ("hassas", hassas)) if d is not False}
    onay = ({"veri_onayla": veri_onayla, "veri_onay_sonuc": veri_onay_sonuc}
            if callable(veri_onayla) and callable(veri_onay_sonuc) else {})
    sinif = siniflandir(mesaj)
    profil = None
    try:
        from davranis import davranis_profili
        profil = davranis_profili(mesaj, sinif)
        SON.update({"davranis_modu": profil.mod, "davranis_derinligi": profil.derinlik,
                    "mizah_izinli": profil.mizah_izinli, "inisiyatif": profil.inisiyatif})
    except Exception:  # davranış seçimi sağlayıcı bağlantısını engellemez
        SON.update({"davranis_modu": "sohbet"})

    core = _core()
    core_context = None
    if core is not None:
        try:
            core_context = core.start_turn(
                provider_class=sinif,
                behavior_profile=profil.sozluk() if profil is not None else {"mod": "sohbet"},
            )
            SON["core_turn_id"] = core_context.turn_id
            SON["core_world_fact_count"] = len(core_context.world_facts)
        except Exception:  # noqa: BLE001 - gözlem altyapısı cevap vermeyi engellemez
            core_context = None

    durum = "failed"
    output_chars = 0
    error_code = None
    try:
        if arac is None:
            arac = _arac_uygun(mesaj, sinif)     # aynı turda araç seçimi sabit kalır
        if sistem is None:
            _istem_kisisel_sifirla()
            try:
                sistem = ember.sistem_metni(
                    mesaj=mesaj, sinif=sinif, core_context=core_context,
                    kanal=kanal, araclar_etkin=bool(arac),
                )
            except TypeError:  # Eski/alternatif test doubles ile geriye uyumluluk
                sistem = ember.sistem_metni(mesaj=mesaj, sinif=sinif)
            if kisisel is False and _istem_kisisel_mi():
                veri["kisisel"] = True     # istem relevant/explicit profil belgesi taşıyor ("always" sayılmaz)
        # Erken yaz: akış yarıda bırakılırsa da (iptal) çağıran geçmişi lekeleyebilsin; araç kullanımı finally'de eklenir.
        SON["kisisel_veri"] = bool(veri.get("kisisel") is True or veri.get("hassas") is True)

        SON["system_chars"] = len(sistem or "")
        SON["history_chars"] = sum(len(str(m.get("content", ""))) for m in (onceki or []) if isinstance(m, dict))

        if os.environ.get("EMBER_DENETIM") == "0":
            try:
                for parca in akis(mesaj, onceki, sistem, dur, sinif, max_token, arac, **onay, **veri):
                    output_chars += len(parca)
                    yield parca
            except RouterHatasi as hata:
                error_code = hata.kod
                raise
            durum = "cancelled" if dur is not None and dur.is_set() else "completed"
            return

        esik = 6000 if sinif == "kod" else esik
        tampon, tasti = "", False
        try:
            for parca in akis(mesaj, onceki, sistem, dur, sinif, max_token, arac, **onay, **veri):
                if tasti:
                    output_chars += len(parca)
                    yield parca
                    continue
                tampon += parca
                if len(tampon) > esik:      # uzun cevap: tamponu boşalt, akışa devam
                    tasti = True
                    output_chars += len(tampon)
                    yield tampon
                    tampon = ""
        except RouterHatasi as hata:
            error_code = hata.kod
            if tampon:
                output_chars += len(tampon)
                yield tampon                # yarıda kalan metni kaybetme
            raise

        if tasti or (dur is not None and dur.is_set()):
            if tampon:
                output_chars += len(tampon)
                yield tampon
            durum = "cancelled" if dur is not None and dur.is_set() else "completed"
            return

        sorunlar = kontrol.kontrol(tampon)
        if sorunlar:
            SON["denetim"] = sorunlar
            ek = ("\n\nKONTROL: Önceki taslağınızda şu kural ihlalleri var: " + "; ".join(sorunlar)
                  + ". Aynı içeriği bu kurallara uyarak baştan yazın. Taslağı ya da bu uyarıyı anmayın.")
            try:
                ikinci = "".join(akis(mesaj, onceki, sistem + ek, dur, sinif, max_token, arac,
                                     **onay, **veri))
            except RouterHatasi:
                ikinci = ""
            kalan = kontrol.kontrol(ikinci) if ikinci.strip() else sorunlar
            if len(kalan) < len(sorunlar):
                tampon = ikinci
                SON["denetim"] = ["yeniden soruldu, kalan: " + ", ".join(kalan) if kalan else "yeniden soruldu, temiz"]
        output_chars += len(tampon)
        yield tampon
        durum = "completed"
    except GeneratorExit:
        durum = "cancelled"
        raise
    finally:
        if durum == "failed" and dur is not None and dur.is_set():
            durum = "cancelled"
        if core is not None and core_context is not None:
            try:
                core.finish_turn(core_context, status=durum, output_chars=output_chars, error_code=error_code)
            except Exception:  # noqa: BLE001 - cleanup hatası yanıtı bastırmamalı
                pass
        SON["kisisel_veri"] = bool(veri.get("kisisel") is True or veri.get("hassas") is True
                                   or _kisisel_arac_kullanildi())
        SON["core_turn_status"] = durum

