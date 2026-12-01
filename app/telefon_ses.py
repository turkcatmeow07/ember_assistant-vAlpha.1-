# -*- coding: utf-8 -*-
"""Telefondan "bas ve konuş": kısa ses kaydını bu bilgisayarda yerel Vosk ile yazıya çevirir.

Akış: telefon tarayıcısı mikrofondan 16 kHz mono 16-bit PCM üretir -> /ses-metin -> burada metne çevrilir
-> metin telefona döner ve normal mesaj gibi gönderilir.

Gizlilik: ses yalnızca bellekte işlenir; diske yazılmaz, günlüğe düşmez, hiçbir dış servise gitmez. Telefondan
bilgisayara giden yol Tailscale'in şifreli bağlantısıdır. Çevrilen metin de günlüğe yazılmaz.
Bu modül PC'nin kendi mikrofonuna dokunmaz.
"""
import importlib.util
import json
import threading
from pathlib import Path

APP = Path(__file__).resolve().parent
ORNEKLEME = 16000
EN_AZ_BAYT = ORNEKLEME * 2 // 5            # 0,2 sn'den kısa kayıt anlamsız
EN_FAZLA_BAYT = 960_000                     # 30 sn (16 kHz x 2 bayt); HTTP 1 MB sınırının altında
_KILIT = threading.Lock()                   # aynı anda tek çeviri: CPU'yu ve belleği korur
_model = {"nesne": None}


class SesHatasi(Exception):
    def __init__(self, kod: int, mesaj: str):
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj


def model_yolu() -> Path:
    return APP / "vosk_model"


def hazir_mi() -> dict:
    """Yükleme yapmadan: çeviri kurulumu hazır mı? (/nabiz içinde gösterilir)"""
    if importlib.util.find_spec("vosk") is None:
        return {"hazir": False, "neden": "Vosk paketi kurulu değil (KUR.bat)."}
    if not model_yolu().is_dir():
        return {"hazir": False, "neden": "Türkçe Vosk modeli yok (KUR.bat)."}
    return {"hazir": True, "neden": ""}


def _modeli_yukle():
    if _model["nesne"] is None:
        durum = hazir_mi()
        if not durum["hazir"]:
            raise SesHatasi(503, durum["neden"])
        try:
            import vosk
            vosk.SetLogLevel(-1)
            _model["nesne"] = vosk.Model(str(model_yolu()))
        except Exception as e:  # noqa: BLE001 - model bozuksa kullanıcıya düz mesaj
            raise SesHatasi(503, f"Vosk modeli yüklenemedi ({type(e).__name__}).") from e
    return _model["nesne"]


def cevir(pcm: bytes) -> str:
    """16 kHz mono int16 little-endian PCM -> metin. Boş dönüş: konuşma anlaşılamadı."""
    if len(pcm) < EN_AZ_BAYT:
        raise SesHatasi(400, "Kayıt çok kısa.")
    if len(pcm) > EN_FAZLA_BAYT:
        raise SesHatasi(413, "Kayıt en fazla 30 saniye olabilir.")
    pcm = pcm[: len(pcm) - (len(pcm) % 2)]
    if not _KILIT.acquire(blocking=False):
        raise SesHatasi(429, "Önceki ses hâlâ çevriliyor, birazdan tekrar dene.")
    try:
        model = _modeli_yukle()
        import vosk
        tanici = vosk.KaldiRecognizer(model, ORNEKLEME)
        for i in range(0, len(pcm), 8000):
            tanici.AcceptWaveform(pcm[i:i + 8000])
        sonuc = json.loads(tanici.FinalResult() or "{}")
        return " ".join(str(sonuc.get("text", "")).split())
    except SesHatasi:
        raise
    except Exception as e:  # noqa: BLE001
        raise SesHatasi(500, f"Ses çevrilemedi ({type(e).__name__}).") from e
    finally:
        _KILIT.release()
