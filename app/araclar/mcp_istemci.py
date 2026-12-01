# -*- coding: utf-8 -*-
"""
MCP istemcisi (stdio sunucuları). Yapılandırma: data/mcp.json (örnek: data/mcp.ornek.json).

    {"sunucular": {
        "dosyalar": {"aktif": true,
                     "komut": "npx", "argumanlar": ["-y", "@modelcontextprotocol/server-filesystem", "C:/ember_alan"],
                     "ortam": {"TOKEN": "${KASA:mcp-dosyalar}"},
                     "okuma_araclari": ["read_text_file", "list_directory"],
                     "tetik": ["dosya", "klasör"]}}}

Kurallar:
  * Varsayılan KAPALI: yalnızca "okuma_araclari" listesindeki araçlar modele verilir. Sunucunun sunduğu diğer araçlar
    durum()'da "kapalı" görünür; açmak için adını listeye senin eklemen gerekir (model ekleyemez).
  * Yazan/silen/gönderen araçlar onay ekranı yazılana kadar listeye EKLENMEMELİDİR.
  * Sunucu süreci senin kullanıcı yetkinle çalışır. npx ile indirilen paket güvendiğin bir paket olmalı.
  * Sırlar yapılandırmaya düz yazılmaz: "${KASA:ad}" Kimlik Bilgisi Kasası'ndan (ya da aynı adlı ortam değişkeninden) okunur.
"""
import asyncio
import json
import os
import re
import shutil
import threading
from pathlib import Path

from . import kayit

try:
    import keyring as _keyring
except ImportError:
    _keyring = None

KLASOR = Path(__file__).resolve().parent.parent
YAPILANDIRMA = KLASOR / "data" / "mcp.json"
KEYRING_SERVIS = "EMBER"
BASLAMA_SURESI = 25     # sn: sunucu açılışı (npx ilk indirme uzun sürebilir)
CAGRI_SURESI = 30
ARAC_AD_TEMIZ = re.compile(r"[^A-Za-z0-9_-]")


def _sir(ifade):
    def coz(m):
        ad = m.group(1)
        v = os.environ.get(ad, "").strip()
        if not v and _keyring is not None:
            try:
                v = _keyring.get_password(KEYRING_SERVIS, ad) or ""
            except Exception:
                v = ""
        return v
    return re.sub(r"\$\{KASA:([A-Za-z0-9_.-]+)\}", coz, str(ifade))


def oku_yapilandirma(yol=None):
    try:
        v = json.loads(Path(yol or YAPILANDIRMA).read_text(encoding="utf-8-sig"))
        return v.get("sunucular", {}) if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def arac_adi(sunucu, arac):
    return ("mcp_" + ARAC_AD_TEMIZ.sub("_", sunucu) + "_" + ARAC_AD_TEMIZ.sub("_", arac))[:64]


def arac_semasi(t):
    """mcp 1.x 'inputSchema', 2.x 'input_schema' adını kullanır; ikisi de desteklenir."""
    for ad in ("input_schema", "inputSchema"):
        v = getattr(t, ad, None)
        if isinstance(v, dict):
            return dict(v)
    return {"type": "object", "properties": {}}


def metni_cikar(sonuc):
    parcalar = []
    for blok in getattr(sonuc, "content", None) or []:
        metin = getattr(blok, "text", None)
        parcalar.append(metin if metin is not None else f"[{getattr(blok, 'type', 'içerik')} içerik atlandı]")
    govde = "\n".join(parcalar).strip() or "(boş sonuç)"
    return ("MCP aracı hata verdi: " + govde) if getattr(sonuc, "isError", False) else govde


class Yonetici:
    def __init__(self, yapilandirma=None):
        self.yapilandirma_yolu = yapilandirma
        self.dongu = None
        self.thread = None
        self._dongu_hazir = threading.Event()
        self.oturumlar = {}     # sunucu -> ClientSession
        self.araclar = {}       # sunucu -> [mcp Tool]
        self.hatalar = {}       # sunucu -> metin
        self._hazir = {}        # sunucu -> threading.Event
        self._kapat = None      # asyncio.Event
        self._gorevler = []
        self.kilit = threading.RLock()

    # -- arka plan döngüsü ---------------------------------------------------
    def _dongu_baslat(self):
        if self.thread and self.thread.is_alive():
            return
        self.dongu = asyncio.new_event_loop()

        def kos():
            asyncio.set_event_loop(self.dongu)
            self._kapat = asyncio.Event()
            self._dongu_hazir.set()
            self.dongu.run_forever()
        self.thread = threading.Thread(target=kos, name="ember-mcp", daemon=True)
        self.thread.start()
        self._dongu_hazir.wait(5)

    async def _sunucu_calis(self, ad, cfg):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        komut = shutil.which(cfg.get("komut", "")) or cfg.get("komut", "")
        ortam = {k: _sir(v) for k, v in (cfg.get("ortam") or {}).items()}
        parametre = StdioServerParameters(command=komut, args=[str(a) for a in cfg.get("argumanlar", [])],
                                          env=ortam or None)
        try:
            with open(os.devnull, "w") as hata_cikis:
                async with stdio_client(parametre, errlog=hata_cikis) as (okuma, yazma):
                    async with ClientSession(okuma, yazma) as oturum:
                        await oturum.initialize()
                        liste = await oturum.list_tools()
                        with self.kilit:
                            self.oturumlar[ad] = oturum
                            self.araclar[ad] = list(liste.tools)
                            self.hatalar.pop(ad, None)
                        self._hazir[ad].set()
                        await self._kapat.wait()
        except Exception as e:
            with self.kilit:
                self.hatalar[ad] = (type(e).__name__ + ": " + str(e))[:200]
        finally:
            with self.kilit:
                self.oturumlar.pop(ad, None)
            self._hazir[ad].set()

    def baslat(self, bekle=True):
        """Etkin sunucuları açar. Zaten açık olanlara dokunmaz."""
        cfg = oku_yapilandirma(self.yapilandirma_yolu)
        aktifler = {a: c for a, c in cfg.items() if isinstance(c, dict) and c.get("aktif") and c.get("komut")}
        if not aktifler:
            return
        try:
            import mcp  # noqa: F401
        except ImportError:
            with self.kilit:
                for a in aktifler:
                    self.hatalar[a] = "mcp paketi kurulu değil (requirements-araclar.txt)"
            return
        self._dongu_baslat()
        for ad, c in aktifler.items():
            if ad in self.oturumlar or ad in self._hazir:
                continue
            self._hazir[ad] = threading.Event()
            asyncio.run_coroutine_threadsafe(self._sunucu_calis(ad, c), self.dongu)
        if bekle:
            for ad in aktifler:
                self._hazir[ad].wait(BASLAMA_SURESI)

    def cagir(self, sunucu, arac, arguman):
        with self.kilit:
            oturum = self.oturumlar.get(sunucu)
        if oturum is None:
            return "MCP sunucusu bağlı değil: " + self.hatalar.get(sunucu, "bilinmeyen neden")
        gelecek = asyncio.run_coroutine_threadsafe(oturum.call_tool(arac, arguman), self.dongu)
        try:
            return metni_cikar(gelecek.result(CAGRI_SURESI))
        except Exception as e:
            gelecek.cancel()
            return "MCP çağrısı başarısız: " + (type(e).__name__ + " " + str(e))[:160]

    def _sarmala(self, sunucu, arac):
        """Argüman adları (ör. 'a', 'sunucu') sarmalayıcı değişkenleriyle çakışmasın diye kapanış kullanılır."""
        def islev(**arguman):
            return self.cagir(sunucu, arac, arguman)
        return islev

    def kaydet(self):
        """İzinli araçları araç kaydına işler. Dönen: (açılan, kapalı_bırakılan) adet."""
        kayit.kaynak_temizle("mcp")
        cfg = oku_yapilandirma(self.yapilandirma_yolu)
        acilan = kapali = 0
        with self.kilit:
            for sunucu, araclar in self.araclar.items():
                izinli = set((cfg.get(sunucu) or {}).get("okuma_araclari") or [])
                tetik = tuple(str(t).lower() for t in (cfg.get(sunucu) or {}).get("tetik") or [])
                for t in araclar:
                    if t.name not in izinli:
                        kapali += 1
                        continue
                    sema = arac_semasi(t)
                    sema.setdefault("type", "object")
                    sema.setdefault("properties", {})
                    kayit.kaydet(kayit.Arac(
                        ad=arac_adi(sunucu, t.name),
                        aciklama=(t.description or t.name)[:400],
                        parametreler=sema,
                        islev=self._sarmala(sunucu, t.name),
                        risk=kayit.OKUMA, kaynak="mcp:" + sunucu, tetik=tetik))
                    acilan += 1
        return acilan, kapali

    def durum(self):
        cfg = oku_yapilandirma(self.yapilandirma_yolu)
        cikti = []
        with self.kilit:
            for ad, c in cfg.items():
                izinli = set((c or {}).get("okuma_araclari") or [])
                cikti.append({
                    "sunucu": ad, "aktif": bool((c or {}).get("aktif")),
                    "bagli": ad in self.oturumlar, "hata": self.hatalar.get(ad, ""),
                    "araclar": [{"ad": t.name, "izinli": t.name in izinli} for t in self.araclar.get(ad, [])]})
        return cikti

    def durdur(self):
        if self.dongu and self._kapat is not None:
            self.dongu.call_soon_threadsafe(self._kapat.set)
        self._hazir.clear()


YONETICI = Yonetici()
