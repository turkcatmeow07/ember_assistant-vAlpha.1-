# -*- coding: utf-8 -*-
"""
EMBER API deposu: model sağlayıcılarının (API'lerin) tek kaynağı. data/apiler.json dosyasında durur.

  - Sayı sınırı yok: istediğiniz kadar API eklenir, çıkarılır, sıralanır, açılıp kapatılır.
  - En az bir API her zaman kalır: son API silinemez, son aktif API kapatılamaz.
  - Sıra öncelik demektir: router yukarıdan aşağıya dener, çalışmayana geçer.
  - "kapsam": "hepsi" ya da "sohbet" (küçük/yedek model; kod ve duygusal konularda yalnızca başka API yoksa kullanılır).
  - Adres OpenAI uyumlu /chat/completions ucu olmalı (Groq, OpenRouter, Google AI Studio, Cerebras, OpenAI, yerel sunucular).
  - API anahtarları Windows Kimlik Bilgisi Kasası (keyring) içinde saklanır.
  - data/apiler.json yalnızca sağlayıcı ayarlarını ve gizli anahtar referansını tutar.

İlk açılışta dosya yoksa ve .env'de GROQ_API_KEY varsa eski kurulum buraya otomatik taşınır.
"""
import json
import math
import os
import secrets
import threading
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import veri_politikasi

try:
    import keyring as _keyring
except ImportError:  # Güvenli saklama paketi yoksa düz metin kaydetmeye düşme.
    _keyring = None

KLASOR = Path(__file__).resolve().parent
DOSYA = KLASOR / "data" / "apiler.json"
GENEL_VERI_AYARI = KLASOR / "data" / "veri_ayari.json"   # {"kisisel_veri_modu": "blocked"}; sır içermez
KILIT = threading.RLock()

GROQ_ADRES = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_KUCUK = "openai/gpt-oss-20b"
KAPSAMLAR = ("hepsi", "sohbet")
MALIYETLER = ("unknown", "free", "paid")
KEYRING_SERVIS = "EMBER"


class ApiHatasi(Exception):
    """mesaj kullanıcıya gösterilir. dene=True: kayıt kuralı değil, bağlantı denemesi başarısız oldu."""
    def __init__(self, mesaj, dene=False):
        super().__init__(mesaj)
        self.dene = dene


# ---------------------------------------------------------------------------
# Dosya
# ---------------------------------------------------------------------------
def _oku():
    try:
        veri = json.loads(DOSYA.read_text(encoding="utf-8-sig"))
        return veri if isinstance(veri, list) else None
    except (OSError, ValueError):
        return None


def _keyring_hazir():
    """Gerçek bir güvenli keyring backend'i var mı? Fail/Null backend'i kabul etme."""
    if _keyring is None:
        return False
    try:
        return float(getattr(_keyring.get_keyring(), "priority", 0)) > 0
    except Exception:
        return False


def _secret_ref(e):
    return e.get("secret_ref") or f"api:{e.get('id', 'unknown')}"


def _secret_yaz(ref, deger):
    if not _keyring_hazir():
        raise ApiHatasi(
            "API anahtarını güvenli saklayamıyorum. Önce GUVENLI_GUNCELLE.bat dosyasını çalıştırıp tekrar deneyin."
        )
    try:
        _keyring.set_password(KEYRING_SERVIS, ref, deger)
    except Exception as exc:
        raise ApiHatasi("Windows Kimlik Bilgisi Kasası'na erişilemedi: " + str(exc)[:140]) from exc


def _secret_oku(e):
    """Gizli anahtarı ortam değişkeninden veya Windows Kimlik Bilgisi Kasası'ndan alır."""
    env_adi = e.get("anahtar_adi", "")
    if env_adi:
        env_degeri = os.environ.get(env_adi, "").strip()
        if env_degeri:
            return env_degeri
    ref = e.get("secret_ref")
    if ref and _keyring_hazir():
        try:
            return _keyring.get_password(KEYRING_SERVIS, ref) or ""
        except Exception:
            return ""
    # Sadece eski dosyaları okurken geçici uyumluluk; ilk yazmada kasaya taşınır.
    return e.get("anahtar", "")


def secret_kaydet(ref, deger):
    """Paylaşılan EMBER kimlik bilgisi kasasına gizli değer yazar."""
    _secret_yaz(str(ref), str(deger or "").strip())


def secret_ref_oku(ref):
    """Kayıtlı gizli değeri döndürür; güvenli kasa kullanılamıyorsa boş döner."""
    if not ref or not _keyring_hazir():
        return ""
    try:
        return _keyring.get_password(KEYRING_SERVIS, str(ref)) or ""
    except Exception:
        return ""


def secret_sil(ref):
    """Gizli değer varsa kasadan siler."""
    if not ref or not _keyring_hazir():
        return
    try:
        _keyring.delete_password(KEYRING_SERVIS, str(ref))
    except Exception:
        pass


def _yaz(liste):
    DOSYA.parent.mkdir(exist_ok=True)
    gecici = DOSYA.with_suffix(".tmp")
    guvenli_liste = []
    for e in liste:
        kayit = dict(e)
        anahtar = str(kayit.pop("anahtar", "") or "").strip()
        env_adi = kayit.get("anahtar_adi", "")
        env_degeri = os.environ.get(env_adi, "").strip() if env_adi else ""
        if anahtar and anahtar != env_degeri:
            ref = _secret_ref(kayit)
            _secret_yaz(ref, anahtar)
            kayit["secret_ref"] = ref
            kayit.pop("anahtar_adi", None)
        guvenli_liste.append(kayit)
    gecici.write_text(json.dumps(guvenli_liste, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(gecici, DOSYA)            # yarım yazılmış dosya kalmasın


def _yeni_id():
    return secrets.token_hex(4)


def _gocur():
    """Dosya yokken eski .env kurulumunu (GROQ_API_KEY) taşır. Anahtar yoksa hiçbir şey yazmaz."""
    anahtar = os.environ.get("GROQ_API_KEY", "").strip()
    if not anahtar:
        return None
    adres = os.environ.get("EMBER_GROQ_ADRES", GROQ_ADRES)
    model = os.environ.get("EMBER_MODEL", GROQ_MODEL)
    # Eski .env anahtarı JSON'a kopyalanmaz; yalnızca ortam değişkeni adı tutulur.
    liste = [{"id": _yeni_id(), "ad": "Groq", "adres": adres, "model": model,
              "anahtar_adi": "GROQ_API_KEY", "aktif": True, "kapsam": "hepsi"}]
    kucuk = os.environ.get("EMBER_MODEL_KUCUK", GROQ_KUCUK).strip()
    if kucuk and kucuk != model:         # eski davranış: küçük model yalnızca sohbette yedek
        liste.append({"id": _yeni_id(), "ad": "Groq küçük", "adres": adres, "model": kucuk,
                      "anahtar_adi": "GROQ_API_KEY", "aktif": True, "kapsam": "sohbet"})
    _yaz(liste)
    return liste


def tum():
    """Tüm API'lerin kopyası (sıra = öncelik)."""
    with KILIT:
        liste = _oku()
        if liste is None:
            liste = _gocur() if not DOSYA.exists() else []
        liste = liste or []
        # Eski sürümden kalan düz metin anahtarları ilk güvenli okumada kasaya taşı.
        degisti = False
        for e in liste:
            eski = str(e.get("anahtar", "") or "").strip()
            if eski:
                ref = _secret_ref(e)
                _secret_yaz(ref, eski)
                e["secret_ref"] = ref
                e.pop("anahtar", None)
                e.pop("anahtar_adi", None)
                degisti = True
        if degisti:
            _yaz(liste)
        sonuc = []
        for e in liste:
            kopya = dict(e)
            kopya["anahtar"] = _secret_oku(e)
            sonuc.append(kopya)
        return sonuc


def aktifler():
    return [e for e in tum() if e.get("aktif", True)]


def var_mi():
    # Etkin görünen bir uzak sağlayıcının anahtarı yoksa sohbet çalışamaz.
    return any(bool(_secret_oku(e)) or yerel_mi(e.get("adres", "")) for e in aktifler())


# ---------------------------------------------------------------------------
# Adresten türeyen ayarlar
# ---------------------------------------------------------------------------
def _host(adres):
    return (urlparse(adres).hostname or "").lower()


def yerel_mi(adres):
    return _host(adres) in ("localhost", "127.0.0.1", "::1")


def token_alani(adres):
    h = _host(adres)
    return "max_completion_tokens" if h.endswith("groq.com") or h.endswith("openai.com") else "max_tokens"


def ek_alanlar(adres, model):
    """Groq'taki gpt-oss modelleri düşünme token'ı harcayıp cevabı boş bırakmasın."""
    if _host(adres).endswith("groq.com") and model.startswith("openai/gpt-oss"):
        return {"reasoning_effort": "low", "include_reasoning": False}
    return {}


def anahtar_al(s):
    """Sağlayıcı sözlüğünden anahtarı çıkarır (keyring, ortam değişkeni veya eski kayıt)."""
    return s.get("anahtar") or _secret_oku(s)


def maske(anahtar):
    if not anahtar:
        return "anahtarsız"
    return anahtar[:4] + "…" + anahtar[-4:] if len(anahtar) >= 12 else "••••"


def sag_sozlugu(e):
    """Depo kaydını router ve ember.py'nin kullandığı biçime çevirir."""
    return {
        "id": e["id"], "ad": e["ad"], "adres": e["adres"], "model": e["model"],
        "anahtar": e.get("anahtar", ""), "yerel": yerel_mi(e["adres"]),
        "ek": ek_alanlar(e["adres"], e["model"]), "token_alani": token_alani(e["adres"]),
        "kapsam": e.get("kapsam", "hepsi"), "maliyet": e.get("maliyet", "unknown"),
        "model_meta": e.get("model_meta", {}),
        "veri_sinifi": veri_politikasi.sinif_oku(e),
        "kisisel_veri_modu": e.get("kisisel_veri_modu"),
    }


def genel_kisisel_veri_modu():
    """Genel kişisel veri modu (sağlayıcıda özel mod yoksa uygulanır).
    Dosya ya da alan yoksa varsayılan (veri_politikasi.VARSAYILAN_MOD); dosya okunamıyor/bozuk ya da değer
    geçersizse fail-closed 'blocked'. Varsayılan ileride değişse bile bozuk ayar sıkı tarafa okunur."""
    try:
        ham = GENEL_VERI_AYARI.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return veri_politikasi.VARSAYILAN_MOD
    except OSError:
        return veri_politikasi.GECERSIZ_MOD
    try:
        veri = json.loads(ham)
    except ValueError:
        return veri_politikasi.GECERSIZ_MOD
    mod = veri.get("kisisel_veri_modu") if isinstance(veri, dict) else veri_politikasi.GECERSIZ_MOD
    if mod is None:
        return veri_politikasi.VARSAYILAN_MOD
    return mod if isinstance(mod, str) and mod in veri_politikasi.MODLAR else veri_politikasi.GECERSIZ_MOD


def genel_kisisel_veri_modu_yaz(mod):
    """Genel modu kaydeder. Geçersiz değer reddedilir; gerçek gönderim iznini router uygular."""
    if not isinstance(mod, str) or mod not in veri_politikasi.MODLAR:
        raise ApiHatasi("Genel kişisel veri modu blocked, needs_approval ya da always_allow olmalı.")
    with KILIT:
        GENEL_VERI_AYARI.parent.mkdir(parents=True, exist_ok=True)
        gecici = GENEL_VERI_AYARI.with_suffix(".tmp")
        gecici.write_text(json.dumps({"kisisel_veri_modu": mod}, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(gecici, GENEL_VERI_AYARI)
    return mod


def router_ayari():
    """router.yapilandirma() çıktısı: aktif API'ler sırayla, kapsama göre rotalar, genel kişisel veri modu."""
    akt = [sag_sozlugu(e) for e in aktifler()]
    sag = {s["id"]: s for s in akt}
    hepsi = [s["id"] for s in akt if s["kapsam"] == "hepsi"]
    sohbet = [s["id"] for s in akt]
    return {"saglayicilar": sag, "rotalar": {"sohbet": sohbet, "kod": hepsi, "duygusal": hepsi},
            "kisisel_veri_modu": genel_kisisel_veri_modu()}


# ---------------------------------------------------------------------------
# Doğrulama ve bağlantı denemesi
# ---------------------------------------------------------------------------
def _temizle(alan, mevcut=None):
    """Formdan gelen alanları denetler. mevcut verilirse boş anahtar eskisini korur."""
    ad = str(alan.get("ad", mevcut["ad"] if mevcut else "")).strip()
    adres = str(alan.get("adres", mevcut["adres"] if mevcut else "")).strip()
    model = str(alan.get("model", mevcut["model"] if mevcut else "")).strip()
    anahtar = str(alan.get("anahtar") or "").strip() or (_secret_oku(mevcut) if mevcut else "")
    kapsam = alan.get("kapsam", mevcut.get("kapsam", "hepsi") if mevcut else "hepsi")
    maliyet = alan.get("maliyet", mevcut.get("maliyet", "unknown") if mevcut else "unknown")
    if "model_meta" in alan:
        model_meta = _model_meta_temizle(alan.get("model_meta"))
    elif mevcut and model == mevcut.get("model"):
        model_meta = _model_meta_temizle(mevcut.get("model_meta"))
    else:
        model_meta = {}
    # Veri etiketi ve kişisel veri izni bu adres+model için verilmiştir; biri değişirse devredilmez.
    ayni_hedef = bool(mevcut) and adres == mevcut.get("adres") and model == mevcut.get("model")
    veri_sinifi, kisisel_mod = _veri_alanlari(alan, mevcut if ayni_hedef else None)
    if not adres.lower().startswith(("http://", "https://")) or not _host(adres):
        raise ApiHatasi("Adres http:// ya da https:// ile başlamalı.")
    if not model:
        raise ApiHatasi("Model adı boş olamaz.")
    if any(c.isspace() for c in anahtar):
        raise ApiHatasi("Anahtarda boşluk olamaz.")
    if not anahtar and not yerel_mi(adres):
        raise ApiHatasi("Anahtar gerekli. Yalnızca yerel sunucularda (localhost) anahtarsız çalışır.")
    if kapsam not in KAPSAMLAR:
        raise ApiHatasi("Kapsam hepsi ya da sohbet olmalı.")
    if maliyet not in MALIYETLER:
        raise ApiHatasi("Maliyet unknown, free ya da paid olmalı.")
    if not ad:
        h = _host(adres)
        ad = "Yerel" if yerel_mi(adres) else (h.split(".")[-2] if h.count(".") else h).capitalize()
    return {"ad": ad[:40], "adres": adres, "model": model, "anahtar": anahtar,
            "kapsam": kapsam, "maliyet": maliyet, "model_meta": model_meta,
            "veri_sinifi": veri_sinifi, "kisisel_veri_modu": kisisel_mod}


def _veri_alanlari(alan, onceki):
    """(veri_sinifi, kisisel_veri_modu). Formdan gelen geçersiz değer reddedilir; dosyadaki bozuk değer
    sıkı tarafa okunur (bilinmiyor / blocked). Mod None ya da boş ise genel varsayılan geçerlidir."""
    if "veri_sinifi" in alan:
        sinif = alan["veri_sinifi"]
        if sinif not in veri_politikasi.VERI_SINIFLARI:
            raise ApiHatasi("Veri sınıfı dogrulanmis_gizli, egitimde_kullanilabilir ya da bilinmiyor olmalı.")
    else:
        sinif = veri_politikasi.sinif_oku(onceki)
    if "kisisel_veri_modu" in alan:
        mod = alan["kisisel_veri_modu"]
        if mod == "":
            mod = None
        if mod is not None and mod not in veri_politikasi.MODLAR:
            raise ApiHatasi("Kişisel veri modu blocked, needs_approval, always_allow ya da boş olmalı.")
    else:
        mod = onceki.get("kisisel_veri_modu") if onceki else None
        if mod is not None:
            mod = veri_politikasi.etkin_mod(onceki)
    return sinif, mod


def _model_meta_temizle(meta):
    """Model kataloğundan gelen sınırlı ve JSON güvenli metadata'yı normalleştirir."""
    if meta is None:
        return {}
    if not isinstance(meta, dict):
        raise ApiHatasi("Model metadata biçimi geçersiz.")
    ucretsiz = meta.get("ucretsiz")
    if ucretsiz is not None and not isinstance(ucretsiz, bool):
        raise ApiHatasi("Modelin ücretsiz metadata'sı true, false ya da null olmalı.")
    sonuc = {"ucretsiz": ucretsiz}
    for alan in ("fiyat_girdi", "fiyat_cikti"):
        deger = meta.get(alan)
        if deger is None:
            sonuc[alan] = None
            continue
        try:
            sayi = float(deger)
        except (TypeError, ValueError):
            raise ApiHatasi("Model fiyat metadata'sı sayı olmalı.")
        if not math.isfinite(sayi) or sayi < 0:
            raise ApiHatasi("Model fiyat metadata'sı negatif ya da sonsuz olamaz.")
        sonuc[alan] = sayi
    baglam = meta.get("baglam")
    if baglam is not None:
        try:
            baglam = int(baglam)
        except (TypeError, ValueError):
            raise ApiHatasi("Model bağlam metadata'sı tam sayı olmalı.")
        if not 1 <= baglam <= 10_000_000:
            raise ApiHatasi("Model bağlam metadata'sı izin verilen aralıkta değil.")
    sonuc["baglam"] = baglam
    tools = meta.get("tools")
    if tools is not None and not isinstance(tools, bool):
        raise ApiHatasi("Model araç metadata'sı true, false ya da null olmalı.")
    sonuc["tools"] = tools
    yetenekler = meta.get("yetenekler", [])
    if not isinstance(yetenekler, list):
        raise ApiHatasi("Model yetenek metadata'sı liste olmalı.")
    sonuc["yetenekler"] = list(dict.fromkeys(str(x).strip().lower()[:32] for x in yetenekler if str(x).strip()))[:16]
    return sonuc


def dene_et(e, zaman=25):
    """Tek ve küçük bir istekle anahtarı, adresi ve modeli dener. (tamam, açıklama) döner."""
    govde = {"model": e["model"], "messages": [{"role": "user", "content": "Merhaba"}],
             token_alani(e["adres"]): 64}
    govde.update(ek_alanlar(e["adres"], e["model"]))
    basliklar = {"Content-Type": "application/json", "User-Agent": "ember/0.1"}
    if e.get("anahtar"):
        basliklar["Authorization"] = "Bearer " + e["anahtar"]
    istek = urllib.request.Request(e["adres"], data=json.dumps(govde).encode("utf-8"),
                                   method="POST", headers=basliklar)
    try:
        with urllib.request.urlopen(istek, timeout=zaman) as y:
            veri = json.loads(y.read().decode("utf-8"))
        if isinstance(veri, dict) and veri.get("choices"):
            return True, "Bağlantı çalışıyor."
        return False, "Cevap beklenen biçimde değil; adres OpenAI uyumlu bir /chat/completions ucu olmalı."
    except urllib.error.HTTPError as h:
        try:
            ham = h.read().decode("utf-8", errors="replace")
            ayrinti = (json.loads(ham).get("error") or {})
            ayrinti = ayrinti.get("message", "") if isinstance(ayrinti, dict) else str(ayrinti)
        except Exception:
            ayrinti = ""
        ayrinti = (ayrinti or "")[:160]
        if h.code in (401, 403):
            return False, "Anahtar reddedildi (HTTP %d)." % h.code
        if h.code == 404:
            return False, "Adres ya da model bulunamadı (HTTP 404). " + ayrinti
        if h.code == 429:
            return True, "Limit dolu ama anahtar kabul edildi."
        if yerel_mi(e["adres"]) and ("unavailable" in ayrinti.lower() or h.code >= 500):
            return False, ("HTTP %d. Yerel yönlendirici bu modeli şu an çalıştıramıyor (arkadaki sağlayıcı "
                           "kapalı, oturumu bitmiş ya da limiti dolu olabilir). \"Çalışanı bul\" ile çalışan "
                           "bir model seçebilirsiniz. " % h.code) + ayrinti
        return False, ("HTTP %d. " % h.code) + ayrinti
    except (urllib.error.URLError, OSError) as x:
        return False, f"Bağlanılamadı: {x}"
    except ValueError:
        return False, "Cevap okunamadı; adres OpenAI uyumlu bir /chat/completions ucu olmalı."


# ---------------------------------------------------------------------------
# Model listesi (yerel yönlendiriciler: 9Router, Ollama, LM Studio ...)
# ---------------------------------------------------------------------------
def modeller_adresi(adres):
    """.../v1/chat/completions -> .../v1/models"""
    p = urlparse(adres)
    yol = p.path.rstrip("/")
    for son in ("/chat/completions", "/completions"):
        if yol.endswith(son):
            yol = yol[: -len(son)]
            break
    return p._replace(path=yol.rstrip("/") + "/models", query="", fragment="").geturl()


def model_listesi(adres, anahtar=""):
    """Sunucudan model/combo ve varsa güvenilir katalog metadata'sı alır."""
    adres = str(adres or "").strip()
    if not adres.lower().startswith(("http://", "https://")) or not _host(adres):
        raise ApiHatasi("Önce adresi yazın (http:// ile başlamalı).")
    basliklar = {"User-Agent": "ember/0.1", "Accept": "application/json"}
    if anahtar:
        basliklar["Authorization"] = "Bearer " + anahtar
    istek = urllib.request.Request(modeller_adresi(adres), headers=basliklar)
    try:
        with urllib.request.urlopen(istek, timeout=15) as y:
            veri = json.loads(y.read().decode("utf-8"))
    except urllib.error.HTTPError as h:
        if h.code in (401, 403):
            raise ApiHatasi("Model listesi için anahtar gerekli (HTTP %d)." % h.code) from h
        raise ApiHatasi("Model listesi alınamadı (HTTP %d)." % h.code) from h
    except (urllib.error.URLError, OSError) as x:
        raise ApiHatasi(f"Sunucuya bağlanılamadı: {x}") from x
    except ValueError as x:
        raise ApiHatasi("Model listesi okunamadı.") from x
    ham = veri.get("data") if isinstance(veri, dict) else veri
    if not isinstance(ham, list):
        raise ApiHatasi("Sunucu model listesi vermedi.")
    sonuc, gorulen = [], set()
    openrouter = _host(adres) == "openrouter.ai"
    for m in ham:
        if isinstance(m, str):
            m = {"id": m}
        if not isinstance(m, dict):
            continue
        kimlik = str(m.get("id") or m.get("name") or "").strip()
        if kimlik and kimlik not in gorulen:
            gorulen.add(kimlik)
            row = {"id": kimlik, "sahip": str(m.get("owned_by") or ""), "ucretsiz": None,
                   "fiyat_girdi": None, "fiyat_cikti": None, "baglam": None, "tools": None, "yetenekler": []}
            pricing = m.get("pricing")
            if isinstance(pricing, dict):
                try:
                    row["fiyat_girdi"] = float(pricing["prompt"])
                    row["fiyat_cikti"] = float(pricing["completion"])
                    if openrouter:
                        row["ucretsiz"] = row["fiyat_girdi"] == 0 and row["fiyat_cikti"] == 0
                except (KeyError, TypeError, ValueError):
                    pass
            try:
                context = int(m.get("context_length"))
                if context > 0:
                    row["baglam"] = context
            except (TypeError, ValueError):
                pass
            arch = m.get("architecture")
            if isinstance(arch, dict):
                modalities = arch.get("input_modalities")
                if isinstance(modalities, list):
                    row["yetenekler"].extend(str(x) for x in modalities[:8])
            params = m.get("supported_parameters")
            if isinstance(params, list):
                row["tools"] = "tools" in params
                if row["tools"]:
                    row["yetenekler"].append("tools")
            sonuc.append(row)
    # OpenRouter'ın bu meta-modeli, anlık ücretsiz model havuzundan uygun olanı seçer.
    # İçerik isteği göndermeden listede görünür ve varsayılan aday yapılabilir.
    if openrouter and "openrouter/free" not in gorulen:
        sonuc.insert(0, {"id": "openrouter/free", "sahip": "OpenRouter", "ucretsiz": True,
                         "fiyat_girdi": 0.0, "fiyat_cikti": 0.0, "baglam": None,
                         "tools": None, "yetenekler": [], "dinamik": True})
    return sonuc[:500]


def modelleri_dene(adres, anahtar, idler, en_cok=12):
    """Verilen modelleri küçük bir istekle paralel dener. [{id, tamam, mesaj}] döner (sıra korunur)."""
    from concurrent.futures import ThreadPoolExecutor
    idler = [str(i) for i in idler if str(i).strip()][:en_cok]

    def bir(model):
        tamam, mesaj = dene_et({"adres": adres, "model": model, "anahtar": anahtar}, zaman=20)
        return {"id": model, "tamam": bool(tamam), "mesaj": mesaj}

    if not idler:
        return []
    with ThreadPoolExecutor(max_workers=4) as havuz:
        return list(havuz.map(bir, idler))


# ---------------------------------------------------------------------------
# Değişiklikler
# ---------------------------------------------------------------------------
def ekle(alan, dene=True):
    temiz = _temizle(alan)
    if dene:
        tamam, mesaj = dene_et(temiz)
        if not tamam:
            raise ApiHatasi(mesaj, dene=True)
    with KILIT:
        liste = tum()
        e = dict(temiz, id=_yeni_id(), aktif=True)
        liste.append(e)
        _yaz(liste)
        return e


def guncelle(kimlik, alan, dene=True):
    with KILIT:
        liste = tum()
        e = next((x for x in liste if x["id"] == kimlik), None)
        if e is None:
            raise ApiHatasi("API bulunamadı.")
        temiz = _temizle(alan, e)
        if dene:
            tamam, mesaj = dene_et(temiz)
            if not tamam:
                raise ApiHatasi(mesaj, dene=True)
        e.update(temiz)
        _yaz(liste)
        return dict(e)


def sil(kimlik):
    with KILIT:
        liste = tum()
        kalan = [e for e in liste if e["id"] != kimlik]
        if len(kalan) == len(liste):
            raise ApiHatasi("API bulunamadı.")
        if not kalan:
            raise ApiHatasi("En az bir API kalmalı. Önce yenisini ekleyin, sonra bunu silin.")
        if not any(e.get("aktif", True) for e in kalan):
            raise ApiHatasi("En az bir aktif API kalmalı. Önce başka bir API'yi açın.")
        silinen = next(x for x in liste if x["id"] == kimlik)
        _yaz(kalan)
        ref = silinen.get("secret_ref")
        if ref and _keyring_hazir():
            try:
                _keyring.delete_password(KEYRING_SERVIS, ref)
            except Exception:
                pass


def aktif_yap(kimlik, aktif):
    with KILIT:
        liste = tum()
        e = next((x for x in liste if x["id"] == kimlik), None)
        if e is None:
            raise ApiHatasi("API bulunamadı.")
        e["aktif"] = bool(aktif)
        if not any(x.get("aktif", True) for x in liste):
            raise ApiHatasi("En az bir aktif API kalmalı.")
        _yaz(liste)


def tasi(kimlik, yon):
    """yon -1: yukarı (daha öncelikli), +1: aşağı."""
    with KILIT:
        liste = tum()
        i = next((n for n, x in enumerate(liste) if x["id"] == kimlik), None)
        if i is None:
            raise ApiHatasi("API bulunamadı.")
        j = i + (-1 if yon < 0 else 1)
        if 0 <= j < len(liste):
            liste[i], liste[j] = liste[j], liste[i]
            _yaz(liste)
