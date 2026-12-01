import telefon_eylem as te


def _url(mesaj):
    r = te.komut_isle(mesaj, True)
    return r[1]["url"] if r and r[1] else None


def test_alarm_rakam_ve_soz():
    assert "HOUR=7;i.android.intent.extra.alarm.MINUTES=30" in _url("alarm kur 7:30")
    assert "HOUR=7;i.android.intent.extra.alarm.MINUTES=30" in _url("yedi buçuk alarm kur")
    assert "HOUR=6;i.android.intent.extra.alarm.MINUTES=45" in _url("altı kırk beş alarm kur")
    assert "HOUR=19" in _url("akşam 7 buçuğa alarm kur")


def test_zamanlayici_sureleri():
    assert "LENGTH=300" in _url("5 dakika sayaç kur")
    assert "LENGTH=90" in _url("doksan saniye zamanlayıcı kur")
    assert "LENGTH=7200" in _url("iki saat zamanlayıcı kur")


def test_spotify():
    assert _url("müzik aç") == "spotify:"
    assert _url("Spotify'da Tarkan çal") == "spotify:search:tarkan"
    assert _url("duman bulutsuzluk özlemi çal").startswith("spotify:search:")


def test_kronometre_durust_cevap():
    c, e = te.komut_isle("kronometre başlat", True)
    assert "standart bir bağlantı yok" in c and e["url"].startswith("intent:#Intent;action=android.intent.action.SHOW_ALARMS")


def test_yanlis_pozitif_yok():
    for m in ["dosyayı aç", "bugün hava nasıl", "alarm nedir", "gitar çalmayı nasıl öğrenirim ve hangi kurs iyi olur sence",
              ]:
        assert te.komut_isle(m, True) is None, m


def test_pc_eylem_uretmez():
    c, e = te.komut_isle("alarm kur 7:30", False)
    assert e is None and "telefon" in c


def test_gecersiz_sema_reddedilir():
    assert not te.eylem_gecerli_mi("javascript:alert(1)")
    assert not te.eylem_gecerli_mi("intent:#Intent;action=android.intent.action.CALL;end")
    assert te.eylem_gecerli_mi("spotify:search:x")
