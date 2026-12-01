# -*- coding: utf-8 -*-
"""Telefon eylemleri: müzik (Spotify), alarm, zamanlayıcı, kronometre.

Bu modül hiçbir şeyi kendisi çalıştırmaz. Açık bir komut tanırsa kullanıcıya bir cevap ve telefonda "Aç"
düğmesine bağlanacak bir bağlantı (Spotify URI'si ya da Android intent) döndürür; bağlantıyı kullanıcı
dokunarak açar. Böylece model ya da bir web sayfası telefonda kendi başına bir şey başlatamaz.

Eylem yalnızca telefondan (uzak istemci) gelen mesajlarda üretilir. Android'in "alarm kur" ekranının
önceden doldurulması cihaza/Chrome sürümüne bağlıdır ve bu ortamda doğrulanamadı.
"""
import re
from urllib.parse import quote

IZINLI_ONEKLER = ("spotify:", "https://open.spotify.com/", "intent:#Intent;action=android.intent.action.SET_ALARM;",
                  "intent:#Intent;action=android.intent.action.SET_TIMER;", "intent:#Intent;action=android.intent.action.SHOW_ALARMS;")

_BIR = {"sıfır": 0, "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9}
_ON = {"on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90}


def _kucuk(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def _sayi(tokenler, i):
    """tokenler[i:] başındaki sayıyı (rakam ya da Türkçe söz) okur -> (değer, kullanılan_token) ya da None."""
    t = tokenler[i] if i < len(tokenler) else ""
    if t.isdigit():
        return int(t), 1
    if t in _ON:
        v = _ON[t]
        if i + 1 < len(tokenler) and tokenler[i + 1] in _BIR and _BIR[tokenler[i + 1]] > 0:
            return v + _BIR[tokenler[i + 1]], 2
        return v, 1
    if t in _BIR:
        return _BIR[t], 1
    return None


def _sayilari(metin):
    """Metindeki 'saat:dakika' biçimlerini ve sayıları sıralı döndürür: [(değer, sonraki_kelime)]"""
    tok = re.sub(r"['’]\w*", "", _kucuk(metin)).replace(":", " : ").replace(".", " ").split()
    sonuc, i = [], 0
    while i < len(tok):
        r = _sayi(tok, i)
        if r:
            sonuc.append((r[0], tok[i + r[1]] if i + r[1] < len(tok) else ""))
            i += r[1]
        else:
            i += 1
    return sonuc


def _saat_dakika(metin):
    k = _kucuk(metin)
    m = re.search(r"\b(\d{1,2})\s*[:.]\s*(\d{2})\b", k)
    if m:
        s, d = int(m.group(1)), int(m.group(2))
    else:
        sayilar = _sayilari(k)
        if not sayilar:
            return None
        s = sayilar[0][0]
        d = 30 if sayilar[0][1].startswith("buçuk") else (sayilar[1][0] if len(sayilar) > 1 and sayilar[1][0] < 60 else 0)
    if "akşam" in k and 1 <= s <= 11:
        s += 12
    return (s, d) if 0 <= s <= 23 and 0 <= d <= 59 else None


def _intent(eylem, ekstra):
    return "intent:#Intent;action=android.intent.action." + eylem + ";" + ";".join(ekstra) + (";" if ekstra else "") + "end"


def eylem_gecerli_mi(url):
    return isinstance(url, str) and len(url) < 600 and url.startswith(IZINLI_ONEKLER)


def komut_isle(mesaj, uzak):
    """Komut tanınırsa (cevap, eylem|None) döner; tanınmazsa None. eylem: {"ad": ..., "url": ...}"""
    m = " ".join((mesaj or "").split())
    if not m or len(m) > 200:
        return None
    k = _kucuk(m).rstrip(" .!?")
    alarm = re.search(r"\balarm\b.*\b(kur|ayarla|çal)|\b(kur|ayarla)\b.*\balarm\b|\balarm kur", k)
    sayac = re.search(r"\b(sayaç|sayac|zamanlayıcı|geri sayım)\b", k) and re.search(r"\b(kur|başlat|ayarla|aç)\b", k)
    kron = re.search(r"\bkronometre\b", k)
    muzik = re.search(r"^(?:ember[, ]+)?(?:spotify['’]?(?:ı|yi|da|de)?|müzik)\s*(?:aç|çal|başlat)$", k)
    cal = re.search(r"^(?:ember[, ]+)?(?:spotify['’]?(?:da|de)\s+)?(.{2,60}?)\s+(?:çal|dinlet)$", k)
    if cal and len(cal.group(1).split()) > 6:
        cal = None
    if not (alarm or sayac or kron or muzik or cal):
        return None
    if not uzak:
        return ("Bu eylemler telefona yöneliktir. Telefondaki EMBER sayfasından söyle ya da yaz.", None)
    if alarm:
        sd = _saat_dakika(m)
        if not sd:
            return ("Alarmı kaç için kuracağımı anlayamadım. Örnek: \"alarm kur 7:30\" ya da \"yedi buçuk alarm kur\".", None)
        s, d = sd
        url = _intent("SET_ALARM", [f"i.android.intent.extra.alarm.HOUR={s}", f"i.android.intent.extra.alarm.MINUTES={d}",
                                    "S.android.intent.extra.alarm.MESSAGE=EMBER"])
        return (f"Alarm {s:02d}:{d:02d} için hazır. Saat uygulaması açılacak; kaydetmek için \"Aç\"a dokun, sonra alarmı onayla.",
                {"ad": f"Alarmı aç ({s:02d}:{d:02d})", "url": url})
    if sayac:
        sayilar = _sayilari(m)
        if not sayilar:
            return ("Süreyi anlayamadım. Örnek: \"5 dakika sayaç kur\".", None)
        n, birim = sayilar[0]
        carpan = 3600 if birim.startswith("saat") else (1 if birim.startswith(("sn", "saniye")) else 60)
        sn = n * carpan
        if not 1 <= sn <= 86400:
            return ("Zamanlayıcı 1 saniye ile 24 saat arasında olmalı.", None)
        url = _intent("SET_TIMER", [f"i.android.intent.extra.alarm.LENGTH={sn}", "S.android.intent.extra.alarm.MESSAGE=EMBER"])
        return (f"{n} {'saat' if carpan == 3600 else ('saniye' if carpan == 1 else 'dakika')} zamanlayıcı hazır. Başlatmak için \"Aç\"a dokun.",
                {"ad": "Zamanlayıcıyı aç", "url": url})
    if kron:
        url = _intent("SHOW_ALARMS", [])
        return ("Android'de kronometreyi doğrudan başlatan standart bir bağlantı yok. Saat uygulamasını açıyorum; Kronometre sekmesine dokun.",
                {"ad": "Saat uygulamasını aç", "url": url})
    if muzik:
        return ("Spotify'ı açıyorum.", {"ad": "Spotify'ı aç", "url": "spotify:"})
    sorgu = cal.group(1).strip()
    if sorgu in {"bunu", "şunu", "bir şey", "müzik", "spotify"}:
        return ("Spotify'ı açıyorum.", {"ad": "Spotify'ı aç", "url": "spotify:"})
    return (f"Spotify'da \"{sorgu}\" için arama hazır. Aç'a dokununca arama sonuçları gelir; çalmayı başlatmak için sonuca dokunman gerekebilir.",
            {"ad": "Spotify'da ara", "url": "spotify:search:" + quote(sorgu, safe="")})
