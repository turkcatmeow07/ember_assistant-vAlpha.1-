"""EMBER için izole Cognee yerel hafıza denemesi.

Bu pilot yalnızca bu dosyada tanımlı örnek EMBER bilgilerini kullanır.
Kullanıcının profilini, sohbet geçmişini veya API ayarlarını okumaz.
"""
from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent
VERI = ROOT / "veri"
SISTEM = VERI / "sistem"
VERI_DEPOSU = VERI / "icerik"
DATASET = "ember_memory_pilot"

# Gerçek kişisel bilgiler yerine güvenli, örnek proje notları.
ORNEK_BILGILER = """
EMBER projesi Python diliyle geliştirilmiş bir Windows kişisel asistanıdır.
EMBER'in çevrimdışı uyandırma sistemi Vosk kullanır.
EMBER'in sesli yanıt üretimi EMA Lightning ile yapılır.
Graphify, EMBER'in kaynak kodu dosyalarını, fonksiyonlarını ve çağrı ilişkilerini proje grafiğine dönüştürür.
Cognee, EMBER için kullanıcı tercihleri ve geçmiş deneyimler gibi uzun süreli kişisel hafıza amacıyla pilot olarak değerlendirilmektedir.
EMBER'in mikrofon arayüzünde üç temel çalışma durumu vardır: mikrofon kapalı, uyandırma bekleniyor ve komut dinleniyor.
EMBER'in hoparlör düğmesi sesli yanıtları kontrol eder; mikrofon düğmesi mikrofon akışını ayrı olarak kontrol eder.
""".strip()

# Her soru için sonuç metninde bulunması gereken anlam parçaları.
# Bir grup içindeki terimlerden biri yeterli; bütün gruplar bulunmalıdır.
SORULAR: list[tuple[str, tuple[tuple[str, ...], ...]]] = [
    ("EMBER hangi programlama diliyle geliştiriliyor?", (("python",),)),
    ("EMBER'in çevrimdışı uyandırma sistemi hangi aracı kullanıyor?", (("vosk",),)),
    (
        "Graphify EMBER projesinde neyi haritalıyor?",
        (("kaynak kodu", "kaynak dosya"), ("çağrı ilişkisi", "fonksiyon")),
    ),
    ("EMBER'in sesli yanıt sistemi hangisi?", (("ema lightning",),)),
    (
        "Mikrofonun hangi üç durumu arayüzde gösteriliyor?",
        (("kapalı",), ("uyandırma bekleniyor",), ("komut dinleniyor",)),
    ),
]


def normalize(metin: str) -> str:
    """Türkçe metni noktalama ve büyük/küçük harf farkından arındır."""
    metin = str(metin).casefold().replace("İ", "i").replace("I", "ı")
    metin = re.sub(r"[^\wçğıöşü]+", " ", metin, flags=re.IGNORECASE)
    return " ".join(metin.split())


def sonuc_metinleri(sonuclar: Any) -> list[str]:
    """Cognee'nin metin, dict veya nesne biçimindeki sonuçlarını güvenli çıkar."""
    bulunan: list[str] = []
    gorulen: set[int] = set()

    def ekle(deger: Any, derinlik: int = 0) -> None:
        if deger is None or derinlik > 5:
            return
        if isinstance(deger, (str, int, float)):
            bulunan.append(str(deger))
            return
        kimlik = id(deger)
        if kimlik in gorulen:
            return
        gorulen.add(kimlik)
        if isinstance(deger, dict):
            for anahtar in ("text", "content", "source", "answer", "result", "metadata"):
                if anahtar in deger:
                    ekle(deger[anahtar], derinlik + 1)
            return
        if isinstance(deger, (list, tuple, set)):
            for parca in deger:
                ekle(parca, derinlik + 1)
            return
        alan_bulundu = False
        for alan in ("text", "content", "source", "answer", "result", "metadata"):
            try:
                deger_alan = getattr(deger, alan, None)
            except Exception:
                deger_alan = None
            if deger_alan is not None:
                alan_bulundu = True
                ekle(deger_alan, derinlik + 1)
        # Bazı Cognee sürümleri sonucu yalnızca nesne repr'i olarak sunabilir.
        if not alan_bulundu:
            bulunan.append(str(deger))

    ekle(sonuclar)
    return bulunan


def dogruluk_kontrolu(sonuclar: Any, beklenen_gruplar: tuple[tuple[str, ...], ...]) -> tuple[bool, list[str]]:
    """Geri çağrılan içerikte her gerekli anlam parçasının olup olmadığını denetle."""
    metin = normalize("\n".join(sonuc_metinleri(sonuclar)))
    eksikler = [
        " / ".join(grup)
        for grup in beklenen_gruplar
        if not any(normalize(terim) in metin for terim in grup)
    ]
    return not eksikler, eksikler


def yerel_ortami_hazirla() -> None:
    """Cognee'nin pilot verilerini bu klasörde tut ve bulut anahtarlarını devre dışı bırak."""
    VERI.mkdir(parents=True, exist_ok=True)
    SISTEM.mkdir(parents=True, exist_ok=True)
    VERI_DEPOSU.mkdir(parents=True, exist_ok=True)
    os.environ["SYSTEM_ROOT_DIRECTORY"] = str(SISTEM.resolve())
    os.environ["DATA_ROOT_DIRECTORY"] = str(VERI_DEPOSU.resolve())
    os.environ["HF_HOME"] = str((VERI / "model_onbellegi").resolve())
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["DO_NOT_TRACK"] = "1"
    os.environ["GRAPH_EXTRACTOR"] = "gliner_demo"

    # Bu pilot LLM API kullanmamalı. Ortamdan gelebilecek anahtarları temizle.
    for key in (
        "LLM_API_KEY",
        "OPENAI_API_KEY",
        "EMBEDDING_API_KEY",
        "BAML_LLM_API_KEY",
    ):
        os.environ[key] = ""


async def calistir() -> int:
    yerel_ortami_hazirla()

    try:
        import cognee  # type: ignore
    except ImportError:
        print("Cognee kurulu değil. Önce HAFIZA_PILOT_KUR.bat dosyasını çalıştırın.")
        return 2

    print("\nEMBER hafıza denemesi başlıyor.")
    print("Yalnızca örnek proje notları kullanılacak; profil veya sohbet dosyaları okunmayacak.")
    print("LLM API anahtarı kapalı. GLiNER çıkarımı ve özetleme yerel olarak seçildi.")
    print("İlk çalışmada model indirilmesi gerekebilir. Kurulum telemetrisi için README notunu okuyun.\n")

    try:
        # GLiNER çıkarımı ve extraction tabanlı özetleme: LLM çağrısını devreden çıkarır.
        await cognee.remember(
            ORNEK_BILGILER,
            dataset_name=DATASET,
            extractor="gliner_demo",
            summary_method="from_extraction",
            self_improvement=False,
        )

        basarili = 0
        for soru, beklenen_gruplar in SORULAR:
            print("-" * 72)
            print(f"SORU: {soru}")
            sonuclar = await cognee.recall(soru, datasets=[DATASET])
            metinler = sonuc_metinleri(sonuclar)
            dogru, eksikler = dogruluk_kontrolu(metinler, beklenen_gruplar)
            if not metinler:
                print("SONUÇ: İlgili bir kayıt bulunamadı. [BAŞARISIZ]")
                continue
            print("BULUNAN KAYITLAR:")
            for metin in metinler[:8]:
                print(f"  {metin[:500]}")
            if dogru:
                basarili += 1
                print("DEĞERLENDİRME: Beklenen bilgi bulundu. [BAŞARILI]")
            else:
                print("DEĞERLENDİRME: Sonuç döndü ama beklenen bilgi doğrulanamadı. [BAŞARISIZ]")
                print("EKSİK ANLAM PARÇALARI: " + "; ".join(eksikler))

        print("\n" + "=" * 72)
        print(f"TÜRKÇE HAFIZA DOĞRULUĞU: {basarili}/{len(SORULAR)}")
        print(f"Deneme veri kümesi: {DATASET}")
        print(f"Yerel kayıt klasörü: {VERI.resolve()}")
        print("Bu pilot ana EMBER sohbetine bağlı değildir ve kişisel hafızayı etkinleştirmez.")
        if basarili < 4:
            print("SONUÇ: Cognee Türkçe hatırlama eşiğini geçemedi; ana sisteme bağlamayın.")
            return 1
        print("SONUÇ: Ön deneme eşiği geçildi. Ana sisteme bağlamadan önce daha geniş test gerekir.")
        return 0
    except Exception as exc:  # Cognee'nin platform/bağımlılık hatalarını anlaşılır göster.
        print("\nHafıza denemesi tamamlanamadı.")
        print(f"Hata türü: {type(exc).__name__}")
        print(f"Ayrıntı: {exc}")
        print("Bu bir deneme ortamıdır; ana EMBER sohbeti ve mevcut verileri etkilenmedi.")
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="EMBER Cognee yerel Türkçe hafıza pilotu")
    parser.parse_args()
    raise SystemExit(asyncio.run(calistir()))


if __name__ == "__main__":
    main()
