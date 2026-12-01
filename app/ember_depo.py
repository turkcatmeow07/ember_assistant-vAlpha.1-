"""EMBER için yerel görev ve hatırlatıcı deposu.

Bu modül yalnızca kayıt saklar. Zamanlayıcı, bildirim, e-posta veya dış işlem başlatmaz.
Tüm SQL parametreli sorgularla yürütülür; silme işlemi yerine arşivleme kullanılır.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator

KOK = Path(__file__).resolve().parent
VARSAYILAN_DB = KOK / "data" / "ember_asistan.db"
GOREV_DURUMLARI = {"acik", "suruyor", "tamamlandi", "arsiv"}
HATIRLATICI_DURUMLARI = {"bekliyor", "gonderildi", "ertelendi", "iptal"}


class DepoHatasi(ValueError):
    """Kullanıcı girdisi veya depo işlemi hatasını anlaşılır biçimde bildirir."""


def _simdi_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _tarih_iso(deger: str | date | datetime | None) -> str | None:
    if deger is None:
        return None
    if isinstance(deger, datetime):
        return deger.isoformat(timespec="seconds")
    if isinstance(deger, date):
        return deger.isoformat()
    if not isinstance(deger, str) or not deger.strip():
        raise DepoHatasi("Tarih YYYY-AA-GG veya ISO biçiminde olmalı.")
    metin = deger.strip()
    try:
        if len(metin) == 10:
            return date.fromisoformat(metin).isoformat()
        return datetime.fromisoformat(metin.replace("Z", "+00:00")).isoformat(timespec="seconds")
    except ValueError as exc:
        raise DepoHatasi("Tarih ISO biçiminde olmalı; örnek: 2026-12-01.") from exc


def _utc_iso(deger: str | datetime) -> str:
    """Hatırlatıcı zamanını UTC'ye normalize et; saat dilimsiz değerleri reddet."""
    try:
        dt = deger if isinstance(deger, datetime) else datetime.fromisoformat(str(deger).replace("Z", "+00:00"))
    except ValueError as exc:
        raise DepoHatasi("Hatırlatıcı zamanı ISO biçiminde olmalı ve saat dilimi içermeli.") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise DepoHatasi("Hatırlatıcı saatinde saat dilimi belirtilmeli; örnek: 2026-12-01T09:00:00+03:00.")
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class EmberDepo:
    """Yerel SQLite görev/hatırlatıcı deposu."""

    def __init__(self, db_yolu: str | Path | None = None):
        self.db_yolu = Path(db_yolu) if db_yolu else VARSAYILAN_DB
        self.db_yolu.parent.mkdir(parents=True, exist_ok=True)
        self._semayi_hazirla()

    @contextmanager
    def _baglan(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_yolu, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _semayi_hazirla(self) -> None:
        with self._baglan() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS gorevler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    parent_id INTEGER REFERENCES gorevler(id) ON DELETE SET NULL,
                    baslik TEXT NOT NULL CHECK(length(trim(baslik)) BETWEEN 1 AND 240),
                    aciklama TEXT NOT NULL DEFAULT '',
                    durum TEXT NOT NULL DEFAULT 'acik' CHECK(durum IN ('acik','suruyor','tamamlandi','arsiv')),
                    oncelik INTEGER NOT NULL DEFAULT 3 CHECK(oncelik BETWEEN 1 AND 5),
                    son_tarih TEXT,
                    proje TEXT,
                    etiketler_json TEXT NOT NULL DEFAULT '[]',
                    olusturuldu TEXT NOT NULL,
                    guncellendi TEXT NOT NULL,
                    tamamlandi TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_gorevler_durum_oncelik
                    ON gorevler(durum, oncelik, son_tarih);
                CREATE INDEX IF NOT EXISTS idx_gorevler_proje ON gorevler(proje);

                CREATE TABLE IF NOT EXISTS hatirlaticilar (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    baslik TEXT NOT NULL CHECK(length(trim(baslik)) BETWEEN 1 AND 240),
                    hatirlatma_utc TEXT NOT NULL,
                    durum TEXT NOT NULL DEFAULT 'bekliyor'
                        CHECK(durum IN ('bekliyor','gonderildi','ertelendi','iptal')),
                    gorev_id INTEGER REFERENCES gorevler(id) ON DELETE SET NULL,
                    olusturuldu TEXT NOT NULL,
                    gonderildi TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_hatirlaticilar_durum_zaman
                    ON hatirlaticilar(durum, hatirlatma_utc);

                CREATE TABLE IF NOT EXISTS islem_kaydi (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    olay TEXT NOT NULL,
                    varlik_turu TEXT NOT NULL,
                    varlik_id INTEGER NOT NULL,
                    ayrinti_json TEXT NOT NULL DEFAULT '{}',
                    olusturuldu TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_islem_kaydi_varlik
                    ON islem_kaydi(varlik_turu, varlik_id, olusturuldu);
                """
            )
            columns = {row[1] for row in db.execute("PRAGMA table_info(gorevler)").fetchall()}
            if "parent_id" not in columns:
                db.execute("ALTER TABLE gorevler ADD COLUMN parent_id INTEGER REFERENCES gorevler(id) ON DELETE SET NULL")
            db.execute("CREATE INDEX IF NOT EXISTS idx_gorevler_parent ON gorevler(parent_id, durum)")

    @staticmethod
    def _satir(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        sonuc = dict(row)
        if "etiketler_json" in sonuc:
            try:
                sonuc["etiketler"] = json.loads(sonuc.pop("etiketler_json"))
            except (TypeError, ValueError):
                sonuc["etiketler"] = []
        return sonuc

    @staticmethod
    def _olay_ekle(db: sqlite3.Connection, olay: str, tur: str, varlik_id: int, ayrinti: dict[str, Any] | None = None) -> None:
        db.execute(
            "INSERT INTO islem_kaydi(olay,varlik_turu,varlik_id,ayrinti_json,olusturuldu) VALUES(?,?,?,?,?)",
            (olay, tur, varlik_id, json.dumps(ayrinti or {}, ensure_ascii=False), _simdi_utc()),
        )

    def gorev_ekle(
        self,
        baslik: str,
        aciklama: str = "",
        oncelik: int = 3,
        son_tarih: str | date | datetime | None = None,
        proje: str | None = None,
        etiketler: list[str] | None = None,
        parent_id: int | None = None,
    ) -> dict[str, Any]:
        baslik = str(baslik).strip()
        if not baslik or len(baslik) > 240:
            raise DepoHatasi("Görev başlığı 1-240 karakter olmalı.")
        if not isinstance(oncelik, int) or isinstance(oncelik, bool) or not 1 <= oncelik <= 5:
            raise DepoHatasi("Öncelik 1 (en yüksek) ile 5 (en düşük) arasında olmalı.")
        if etiketler is None:
            etiketler = []
        if not isinstance(etiketler, list) or len(etiketler) > 20 or any(not isinstance(x, str) for x in etiketler):
            raise DepoHatasi("Etiketler en fazla 20 metin değerinden oluşmalı.")
        if parent_id is not None and (not isinstance(parent_id, int) or isinstance(parent_id, bool) or parent_id < 1):
            raise DepoHatasi("Üst görev kimliği pozitif bir tam sayı olmalı.")
        simdi = _simdi_utc()
        with self._baglan() as db:
            if parent_id is not None:
                parent = db.execute("SELECT id,parent_id,durum,proje FROM gorevler WHERE id=?", (parent_id,)).fetchone()
                if parent is None:
                    raise DepoHatasi("Alt görevin üst görevi bulunamadı.")
                if parent["parent_id"] is not None:
                    raise DepoHatasi("Görev hiyerarşisi tek alt görev düzeyiyle sınırlı.")
                if parent["durum"] in {"tamamlandi", "arsiv"}:
                    raise DepoHatasi("Tamamlanmış veya arşivlenmiş göreve alt görev eklenemez.")
            cur = db.execute(
                """INSERT INTO gorevler(parent_id,baslik,aciklama,oncelik,son_tarih,proje,etiketler_json,olusturuldu,guncellendi)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (parent_id, baslik, str(aciklama), oncelik, _tarih_iso(son_tarih), str(proje).strip() if proje else None,
                 json.dumps(etiketler, ensure_ascii=False), simdi, simdi),
            )
            gorev_id = int(cur.lastrowid)
            self._olay_ekle(db, "gorev_olusturuldu", "gorev", gorev_id,
                            {"oncelik": oncelik, "parent_id": parent_id})
            row = db.execute("SELECT * FROM gorevler WHERE id=?", (gorev_id,)).fetchone()
            return self._satir(row) or {}

    def gorev_getir(self, gorev_id: int) -> dict[str, Any] | None:
        with self._baglan() as db:
            return self._satir(db.execute("SELECT * FROM gorevler WHERE id=?", (int(gorev_id),)).fetchone())

    def gorevleri_listele(self, durum: str | None = None, proje: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if durum is not None and durum not in GOREV_DURUMLARI:
            raise DepoHatasi("Geçersiz görev durumu.")
        if not 1 <= int(limit) <= 500:
            raise DepoHatasi("Liste sınırı 1-500 arasında olmalı.")
        kosullar: list[str] = []
        params: list[Any] = []
        if durum:
            kosullar.append("durum=?")
            params.append(durum)
        if proje:
            kosullar.append("proje=?")
            params.append(proje)
        where = " WHERE " + " AND ".join(kosullar) if kosullar else ""
        with self._baglan() as db:
            rows = db.execute(
                f"SELECT * FROM gorevler{where} ORDER BY oncelik ASC, son_tarih IS NULL, son_tarih ASC, id DESC LIMIT ?",
                (*params, int(limit)),
            ).fetchall()
            return [self._satir(row) or {} for row in rows]

    def gorev_durumunu_guncelle(self, gorev_id: int, durum: str) -> dict[str, Any]:
        if durum not in GOREV_DURUMLARI:
            raise DepoHatasi("Görev durumu acik, suruyor, tamamlandi veya arsiv olmalı.")
        simdi = _simdi_utc()
        tamamlandi = simdi if durum == "tamamlandi" else None
        with self._baglan() as db:
            row = db.execute("SELECT parent_id,durum FROM gorevler WHERE id=?", (int(gorev_id),)).fetchone()
            if row is None:
                raise DepoHatasi("Bu numarayla bir görev bulunamadı.")
            if row["parent_id"] is not None and durum in {"acik", "suruyor"}:
                parent = db.execute("SELECT durum FROM gorevler WHERE id=?", (row["parent_id"],)).fetchone()
                if parent is None or parent["durum"] in {"tamamlandi", "arsiv"}:
                    raise DepoHatasi("Tamamlanmış veya arşivlenmiş üst görevin alt işi yeniden açılamaz.")
            if durum in {"tamamlandi", "arsiv"} and row["parent_id"] is None:
                open_children = db.execute(
                    "SELECT COUNT(*) FROM gorevler WHERE parent_id=? AND durum NOT IN ('tamamlandi','arsiv')",
                    (int(gorev_id),),
                ).fetchone()[0]
                if open_children:
                    raise DepoHatasi("Üst görev, tüm alt görevler tamamlanana veya arşivlenene kadar kapatılamaz.")
            cur = db.execute(
                "UPDATE gorevler SET durum=?,guncellendi=?,tamamlandi=? WHERE id=?",
                (durum, simdi, tamamlandi, int(gorev_id)),
            )
            if cur.rowcount == 0:
                raise DepoHatasi("Bu numarayla bir görev bulunamadı.")
            self._olay_ekle(db, "gorev_durumu_degisti", "gorev", int(gorev_id), {"durum": durum})
            return self._satir(db.execute("SELECT * FROM gorevler WHERE id=?", (int(gorev_id),)).fetchone()) or {}

    def gorev_arsivle(self, gorev_id: int) -> dict[str, Any]:
        return self.gorev_durumunu_guncelle(gorev_id, "arsiv")

    def hatirlatici_ekle(self, baslik: str, zaman: str | datetime, gorev_id: int | None = None) -> dict[str, Any]:
        baslik = str(baslik).strip()
        if not baslik or len(baslik) > 240:
            raise DepoHatasi("Hatırlatıcı başlığı 1-240 karakter olmalı.")
        zaman_utc = _utc_iso(zaman)
        with self._baglan() as db:
            if gorev_id is not None and db.execute("SELECT 1 FROM gorevler WHERE id=?", (int(gorev_id),)).fetchone() is None:
                raise DepoHatasi("Bağlanacak görev bulunamadı.")
            cur = db.execute(
                "INSERT INTO hatirlaticilar(baslik,hatirlatma_utc,gorev_id,olusturuldu) VALUES(?,?,?,?)",
                (baslik, zaman_utc, int(gorev_id) if gorev_id is not None else None, _simdi_utc()),
            )
            rid = int(cur.lastrowid)
            self._olay_ekle(db, "hatirlatici_olusturuldu", "hatirlatici", rid, {"gorev_id": gorev_id})
            row = db.execute("SELECT * FROM hatirlaticilar WHERE id=?", (rid,)).fetchone()
            return dict(row) if row else {}

    def hatirlaticilari_listele(self, durum: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if durum is not None and durum not in HATIRLATICI_DURUMLARI:
            raise DepoHatasi("Geçersiz hatırlatıcı durumu.")
        if not 1 <= int(limit) <= 500:
            raise DepoHatasi("Liste sınırı 1-500 arasında olmalı.")
        with self._baglan() as db:
            if durum:
                rows = db.execute(
                    "SELECT * FROM hatirlaticilar WHERE durum=? ORDER BY hatirlatma_utc DESC LIMIT ?",
                    (durum, int(limit)),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM hatirlaticilar ORDER BY hatirlatma_utc DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
            return [dict(row) for row in rows]

    def bekleyen_hatirlaticilar(self, simdi: str | datetime | None = None, limit: int = 100) -> list[dict[str, Any]]:
        an = _utc_iso(simdi) if simdi is not None else _simdi_utc()
        if not 1 <= int(limit) <= 500:
            raise DepoHatasi("Liste sınırı 1-500 arasında olmalı.")
        with self._baglan() as db:
            rows = db.execute(
                "SELECT * FROM hatirlaticilar WHERE durum IN ('bekliyor','ertelendi') AND hatirlatma_utc<=? ORDER BY hatirlatma_utc LIMIT ?",
                (an, int(limit)),
            ).fetchall()
            return [dict(row) for row in rows]

    def hatirlatici_durumunu_guncelle(self, hatirlatici_id: int, durum: str) -> dict[str, Any]:
        if durum not in HATIRLATICI_DURUMLARI:
            raise DepoHatasi("Geçersiz hatırlatıcı durumu.")
        if durum == "ertelendi":
            raise DepoHatasi("Erteleme için yeni saat de belirtilmeli; hatirlatici_ertele metodunu kullanın.")
        gonderildi = _simdi_utc() if durum == "gonderildi" else None
        with self._baglan() as db:
            cur = db.execute(
                "UPDATE hatirlaticilar SET durum=?,gonderildi=? WHERE id=?",
                (durum, gonderildi, int(hatirlatici_id)),
            )
            if cur.rowcount == 0:
                raise DepoHatasi("Bu numarayla bir hatırlatıcı bulunamadı.")
            self._olay_ekle(db, "hatirlatici_durumu_degisti", "hatirlatici", int(hatirlatici_id), {"durum": durum})
            row = db.execute("SELECT * FROM hatirlaticilar WHERE id=?", (int(hatirlatici_id),)).fetchone()
            return dict(row) if row else {}

    def hatirlatici_ertele(self, hatirlatici_id: int, yeni_zaman: str | datetime) -> dict[str, Any]:
        zaman_utc = _utc_iso(yeni_zaman)
        with self._baglan() as db:
            cur = db.execute(
                "UPDATE hatirlaticilar SET hatirlatma_utc=?,durum='ertelendi',gonderildi=NULL WHERE id=?",
                (zaman_utc, int(hatirlatici_id)),
            )
            if cur.rowcount == 0:
                raise DepoHatasi("Bu numarayla bir hatırlatıcı bulunamadı.")
            self._olay_ekle(db, "hatirlatici_erteleme", "hatirlatici", int(hatirlatici_id), {"hatirlatma_utc": zaman_utc})
            row = db.execute("SELECT * FROM hatirlaticilar WHERE id=?", (int(hatirlatici_id),)).fetchone()
            return dict(row) if row else {}

    def islem_gecmisi(self, varlik_turu: str, varlik_id: int, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= int(limit) <= 500:
            raise DepoHatasi("Liste sınırı 1-500 arasında olmalı.")
        with self._baglan() as db:
            rows = db.execute(
                "SELECT * FROM islem_kaydi WHERE varlik_turu=? AND varlik_id=? ORDER BY id DESC LIMIT ?",
                (varlik_turu, int(varlik_id), int(limit)),
            ).fetchall()
            return [dict(row) for row in rows]
