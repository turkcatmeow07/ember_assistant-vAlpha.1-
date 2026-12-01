"""Çalıştır: python app/en2tr_phonetic.py --download-lists   sonra   python -m pytest"""
from pathlib import Path
import importlib.util
import pytest
from en2tr_phonetic import EnglishNormalizer, arpabet_to_turkish, harmonize_suffix

D = Path(__file__).resolve().parents[1] / "app" / "data"
n = EnglishNormalizer(turkish_words=D / "tr_50k.txt", english_words=D / "en_50k.txt")
pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("cmudict") is None,
    reason="Fonem sözlüğü cmudict kurulu değil; requirements-voice.txt gerekir",
)

WORDS = {  # kelime -> beklenen okunuş (fonemden)
    "meeting": "miiting", "update": "apdeyt", "download": "davnloud", "online": "onlayn",
    "keyboard": "kiibord", "firmware": "förmveir", "password": "pesvörd", "Python": "payton",
    "Groq": "grok", "Claude": "kloud", "Whisper": "vispır", "server": "sörvır",
    "idea": "aydiya", "theatre": "tiyıtır", "thank": "tenk", "finger": "fingır",
}
@pytest.mark.parametrize("w,exp", WORDS.items())
def test_respell(w, exp):
    assert n.respell(w) == exp

CASES = {
    "Python'ı kurdum": "payton'u kurdum",            # ek, okunuşa göre uyumlanır
    "Wi-Fi'ye bağlan": "vayfay'a bağlan",            # ünsüzle biten kökte tampon y düşer
    "meeting'e gel": "miiting'e gel",
    "YouTube iPhone macOS": "yutub ayfon mek o es",
    "OpenAI ve ChatGPT": "opın ey ay ve çet cii pii tii",
    "API GPU TRT TBMM": "ey pii ay cii pii yu TRT TBMM",
    "Yani haber polis telefon anne adresinde": "Yani haber polis telefon anne adresinde",
    "can ve Ali geldi, Ember hazır": "can ve Ali geldi, embır hazır",
    "EMBER hazır, ember dedi, EMBER'e sor": "embır hazır, embır dedi, embır'a sor",
    "1,000 kişi, $1,299.99, 3.5": "1000 kişi, $1299,99, 3,5",
    "saat 14.30'da, 1.000 kişi, sürüm 3.5": "saat 14.30'da, 1.000 kişi, sürüm 3.5",
    "EMA'nın sesi, Ema ve EMA": "ema'nın sesi, ema ve ema",
    "info@ornek.com": "info@ornek.com",
}
@pytest.mark.parametrize("src,exp", CASES.items())
def test_normalize(src, exp):
    assert n.normalize(src) == exp

def test_hiatus_and_ng():
    assert arpabet_to_turkish("AY0 D IY1 AH0".split(), "idea") == "aydiya"
    assert arpabet_to_turkish("TH IH1 NG K".split(), "think") == "tink"

@pytest.mark.parametrize("root,suf,exp", [("payton", "ı", "u"), ("grok", "da", "ta"), ("klod", "dan", "dan"),
                                          ("miting", "e", "e"), ("vispır", "e", "a"), ("kontrol", "ü", "ü")])
def test_suffix(root, suf, exp):
    assert harmonize_suffix(root, suf) == exp
