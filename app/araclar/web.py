# -*- coding: utf-8 -*-
"""
İnternet araçları: web_ara (arama) ve web_oku (sayfa okuma).

web_ara arka uçları (sırayla, ilk hazır olan; data/araclar.json "arama" ile sabitlenebilir):
  1. tavily  : TAVILY_API_KEY (ortam ya da Kimlik Bilgisi Kasası "web:tavily"). Ücretsiz katman var, kart gerekmez
               (aylık yaklaşık bin kredi, 2026-11 kaynaklı; sağlayıcı sayfasından doğrula).
  2. brave   : BRAVE_API_KEY ("web:brave"). Ücretsiz katman koşulları 2026'da değişti, kart isteyebilir; doğrula.
  3. ddgs    : anahtarsız DuckDuckGo (pip install ddgs). Resmî API değil, kırılgan olabilir. Sıfır liralık varsayılan.

web_oku: yalnızca http/https; özel/yerel ağ adresleri engellenir (SSRF), yönlendirmeler her adımda yeniden
denetlenir, bağlantı doğrulanan IP'ye sabitlenir, boyut ve süre sınırlıdır.
"""
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import urllib.parse
from html.parser import HTMLParser

from . import kayit

try:
    import keyring as _keyring
except ImportError:
    _keyring = None

KEYRING_SERVIS = "EMBER"
ISTEK_SURESI = 12
GOVDE_SINIRI = 600_000       # bayt
EN_FAZLA_YONLENDIRME = 4
IZINLI_PORTLAR = {80, 443, 8080, 8443}
UA = "Mozilla/5.0 (compatible; EMBER/0.2; kisisel-asistan)"


class WebHatasi(Exception):
    pass


# ---------------------------------------------------------------------------
# Anahtarlar
# ---------------------------------------------------------------------------
def sir_al(ad):
    """ad: 'tavily' | 'brave'. Önce ortam değişkeni, sonra Kimlik Bilgisi Kasası."""
    env = os.environ.get(ad.upper() + "_API_KEY", "").strip()
    if env:
        return env
    if _keyring is not None:
        try:
            return (_keyring.get_password(KEYRING_SERVIS, "web:" + ad) or "").strip()
        except Exception:
            return ""
    return ""


def sir_yaz(ad, deger):
    if _keyring is None:
        raise WebHatasi("keyring kurulu değil; GUVENLI_GUNCELLE.bat çalıştır.")
    _keyring.set_password(KEYRING_SERVIS, "web:" + ad, deger)


# ---------------------------------------------------------------------------
# Güvenli getirme (SSRF korumalı)
# ---------------------------------------------------------------------------
def _ip_guvenli(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.is_global and not a.is_multicast


def _cozumle(host, port):
    """Ana makine adını IP listesine çevirir (testlerde değiştirilebilir)."""
    bilgi = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [b[4][0] for b in bilgi]


def url_ayir(url):
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https"):
        raise WebHatasi("yalnızca http ve https adresleri okunur")
    if p.username or p.password:
        raise WebHatasi("kullanıcı bilgisi içeren adres reddedildi")
    if not p.hostname:
        raise WebHatasi("adres geçersiz")
    port = p.port or (443 if p.scheme == "https" else 80)
    if port not in IZINLI_PORTLAR:
        raise WebHatasi(f"{port} portu izinli değil")
    return p, port


def guvenli_ip(host, port):
    try:
        ipler = _cozumle(host, port)
    except OSError as e:
        raise WebHatasi("adres çözülemedi: " + str(e)[:80])
    if not ipler:
        raise WebHatasi("adres çözülemedi")
    for ip in ipler:
        if not _ip_guvenli(ip):
            raise WebHatasi("yerel ya da özel ağ adresine gidilmez")
    return ipler[0]


class _SabitHTTP(http.client.HTTPConnection):
    def __init__(self, host, port, ip, **kw):
        super().__init__(host, port, **kw)
        self._ip = ip

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


class _SabitHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, port, ip, **kw):
        super().__init__(host, port, context=ssl.create_default_context(), **kw)
        self._ip = ip

    def connect(self):
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def getir(url, en_fazla=GOVDE_SINIRI):
    """(son_url, durum, başlıklar, gövde_bayt). Her yönlendirmede adres yeniden denetlenir."""
    for _ in range(EN_FAZLA_YONLENDIRME + 1):
        p, port = url_ayir(url)
        ip = guvenli_ip(p.hostname, port)
        Baglanti = _SabitHTTPS if p.scheme == "https" else _SabitHTTP
        b = Baglanti(p.hostname, port, ip, timeout=ISTEK_SURESI)
        yol = (p.path or "/") + ("?" + p.query if p.query else "")
        try:
            b.request("GET", yol, headers={"User-Agent": UA, "Accept": "text/html,text/plain;q=0.9,*/*;q=0.1",
                                           "Accept-Encoding": "identity", "Accept-Language": "tr,en;q=0.7"})
            r = b.getresponse()
            if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"):
                url = urllib.parse.urljoin(url, r.getheader("Location"))
                continue
            govde = r.read(en_fazla + 1)[:en_fazla]
            return url, r.status, {k.lower(): v for k, v in r.getheaders()}, govde
        except (OSError, http.client.HTTPException, ssl.SSLError) as e:
            raise WebHatasi("bağlantı hatası: " + str(e)[:100])
        finally:
            b.close()
    raise WebHatasi("çok fazla yönlendirme")


class _MetinCikar(HTMLParser):
    ATLA = {"script", "style", "noscript", "svg", "head", "template", "iframe", "nav", "footer", "form"}
    BLOK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parcalar, self.baslik, self._atla, self._baslikta = [], "", 0, False

    def handle_starttag(self, tag, attrs):
        if tag in self.ATLA:
            self._atla += 1
        elif tag == "title":
            self._baslikta = True
        elif tag in self.BLOK:
            self.parcalar.append("\n")

    def handle_endtag(self, tag):
        if tag in self.ATLA and self._atla:
            self._atla -= 1
        elif tag == "title":
            self._baslikta = False
        elif tag in self.BLOK:
            self.parcalar.append("\n")

    def handle_data(self, veri):
        if self._baslikta:
            self.baslik += veri
        elif not self._atla:
            self.parcalar.append(veri)


def _karakter_kumesi(basliklar, govde):
    m = re.search(r"charset=([\w-]+)", basliklar.get("content-type", ""), re.I)
    if not m:
        m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", govde[:2048], re.I)
        ad = m.group(1).decode("ascii", "ignore") if m else "utf-8"
    else:
        ad = m.group(1)
    try:
        "x".encode(ad)
        return ad
    except LookupError:
        return "utf-8"


def html_metne(govde, basliklar=None):
    basliklar = basliklar or {}
    metin = govde.decode(_karakter_kumesi(basliklar, govde), errors="replace")
    ayir = _MetinCikar()
    try:
        ayir.feed(metin)
    except Exception:
        pass
    ham = "".join(ayir.parcalar)
    satirlar = [re.sub(r"[ \t\u00a0]+", " ", s).strip() for s in ham.splitlines()]
    temiz = "\n".join(s for s in satirlar if s)
    return ayir.baslik.strip(), re.sub(r"\n{3,}", "\n\n", temiz)


def web_oku(url, en_cok_karakter=3500):
    try:
        son, durum, basliklar, govde = getir(url)
    except WebHatasi as e:
        return "Sayfa okunamadı: " + str(e)
    if durum >= 400:
        return f"Sayfa okunamadı: HTTP {durum}"
    tur = basliklar.get("content-type", "").lower()
    if tur and not any(t in tur for t in ("text/", "xml", "json")):
        return f"Bu içerik türü okunmaz ({tur.split(';')[0]})."
    if "html" in tur or govde.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
        baslik, metin = html_metne(govde, basliklar)
    else:
        baslik, metin = "", govde.decode(_karakter_kumesi(basliklar, govde), errors="replace")
    try:
        en_cok_karakter = max(500, min(int(en_cok_karakter), 6000))
    except (TypeError, ValueError):
        en_cok_karakter = 3500
    kirpildi = len(metin) > en_cok_karakter
    metin = metin[:en_cok_karakter]
    alan = urllib.parse.urlsplit(son).hostname or ""
    return (f"Site: {alan}\nBaşlık: {baslik}\n\n{metin}" + ("\n[sayfa kırpıldı]" if kirpildi else "")).strip()


# ---------------------------------------------------------------------------
# Arama
# ---------------------------------------------------------------------------
def _json_istek(url, yontem="GET", basliklar=None, govde=None):
    p, port = url_ayir(url)
    ip = guvenli_ip(p.hostname, port)
    Baglanti = _SabitHTTPS if p.scheme == "https" else _SabitHTTP
    b = Baglanti(p.hostname, port, ip, timeout=ISTEK_SURESI)
    h = {"User-Agent": UA, "Accept": "application/json", "Accept-Encoding": "identity"}
    h.update(basliklar or {})
    veri = json.dumps(govde).encode("utf-8") if govde is not None else None
    if veri is not None:
        h["Content-Type"] = "application/json"
    try:
        b.request(yontem, (p.path or "/") + ("?" + p.query if p.query else ""), body=veri, headers=h)
        r = b.getresponse()
        ham = r.read(2_000_000)
        if r.status >= 400:
            raise WebHatasi(f"arama servisi HTTP {r.status}")
        return json.loads(ham.decode("utf-8", "replace"))
    except (OSError, http.client.HTTPException, ssl.SSLError, ValueError) as e:
        raise WebHatasi("arama servisi hatası: " + str(e)[:100])
    finally:
        b.close()


def _tavily(sorgu, adet):
    v = _json_istek("https://api.tavily.com/search", "POST",
                    {"Authorization": "Bearer " + sir_al("tavily")},
                    {"query": sorgu, "max_results": adet, "search_depth": "basic"})
    return [(r.get("title", ""), r.get("url", ""), r.get("content", "")) for r in v.get("results", [])]


def _brave(sorgu, adet):
    q = urllib.parse.urlencode({"q": sorgu, "count": adet})
    v = _json_istek("https://api.search.brave.com/res/v1/web/search?" + q, "GET",
                    {"X-Subscription-Token": sir_al("brave")})
    return [(r.get("title", ""), r.get("url", ""), r.get("description", ""))
            for r in (v.get("web") or {}).get("results", [])]


def _ddgs(sorgu, adet):
    try:
        from ddgs import DDGS
    except ImportError:
        raise WebHatasi("anahtarsız arama için 'pip install ddgs' gerekir")
    try:
        return [(r.get("title", ""), r.get("href", ""), r.get("body", ""))
                for r in DDGS().text(sorgu, max_results=adet)]
    except Exception as e:
        raise WebHatasi("DuckDuckGo araması başarısız: " + str(e)[:100])


def arka_uclar(tercih="otomatik"):
    """Sıralı (ad, işlev) listesi; yalnızca hazır olanlar."""
    hepsi = []
    if sir_al("tavily"):
        hepsi.append(("tavily", _tavily))
    if sir_al("brave"):
        hepsi.append(("brave", _brave))
    try:
        import ddgs  # noqa: F401
        hepsi.append(("ddgs", _ddgs))
    except ImportError:
        pass
    if tercih != "otomatik":
        hepsi = [h for h in hepsi if h[0] == tercih]
    return hepsi


def arama_hazir_mi(tercih="otomatik"):
    return bool(arka_uclar(tercih))


def web_ara(sorgu, adet=5, tercih="otomatik"):
    sorgu = str(sorgu or "").strip()[:300]
    if not sorgu:
        return "Boş arama."
    try:
        adet = max(1, min(int(adet), 8))
    except (TypeError, ValueError):
        adet = 5
    uclar = arka_uclar(tercih)
    if not uclar:
        return "Arama kapalı: anahtar yok ve ddgs kurulu değil."
    son_hata = ""
    for ad, islev in uclar:
        try:
            sonuc = islev(sorgu, adet)
        except WebHatasi as e:
            son_hata = f"{ad}: {e}"
            continue
        if not sonuc:
            son_hata = f"{ad}: sonuç yok"
            continue
        satirlar = []
        for i, (baslik, url, ozet) in enumerate(sonuc[:adet], 1):
            alan = urllib.parse.urlsplit(url).hostname or ""
            ozet = re.sub(r"\s+", " ", ozet or "").strip()[:300]
            satirlar.append(f"{i}. {baslik.strip()[:120]} ({alan})\n   {ozet}\n   {url}")
        return "\n".join(satirlar)
    return "Arama sonuç vermedi. " + son_hata


def kaydet(tercih="otomatik"):
    """Web araçlarını kayda alır. Arama arka ucu yoksa yalnızca web_oku verilir."""
    kayit.kaynak_temizle("web")
    if arama_hazir_mi(tercih):
        kayit.kaydet(kayit.Arac(
            ad="web_ara",
            aciklama="İnternette arama yapar; güncel bilgi, haber, fiyat, hava, skor gibi şeyler için kullan. "
                     "Kısa ve net bir arama cümlesi yaz. Sonuçta başlık, site ve özet gelir.",
            parametreler={"type": "object", "properties": {
                "sorgu": {"type": "string", "description": "arama cümlesi"},
                "adet": {"type": "integer", "description": "kaç sonuç (1-8), varsayılan 5"}},
                "required": ["sorgu"]},
            islev=lambda sorgu, adet=5: web_ara(sorgu, adet, tercih),
            kaynak="web",
            tetik=("internet", "araştır", "arastir", "google", "haber", "güncel", "guncel", "son dakika",
                   "hava durumu", "dolar", "euro", "borsa", "skor", "maç", "web", "araştırma", "fiyatı",
                   "kaç tl", "ne kadar oldu", "kim kazandı")))
    kayit.kaydet(kayit.Arac(
        ad="web_oku",
        aciklama="Verilen internet adresindeki sayfayı okuyup düz metin olarak getirir. Arama sonucundaki "
                 "bir bağlantıyı ya da kullanıcının verdiği adresi ayrıntılı okumak için kullan.",
        parametreler={"type": "object", "properties": {
            "url": {"type": "string", "description": "http veya https adresi"},
            "en_cok_karakter": {"type": "integer", "description": "en fazla kaç karakter (500-6000)"}},
            "required": ["url"]},
        islev=lambda url, en_cok_karakter=3500: web_oku(url, en_cok_karakter),
        kaynak="web",
        tetik=("http://", "https://", "www.", "sayfayı oku", "siteyi oku", "linki oku")))
