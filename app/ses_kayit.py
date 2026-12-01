# -*- coding: utf-8 -*-
"""Ham/temiz STT metnini eşleştirerek saklar; ses baytlarını kabul etmez."""
import sqlite3
import time
from pathlib import Path

DB = Path(__file__).resolve().parent / "data" / "ses_transcripts.db"
LIMIT = 200


def kaydet(raw_text, clean_text, source, stt_provider="", stt_ms=0,
           cleaner_provider="", cleaner_ms=0):
    raw = str(raw_text or "")[:4000]
    clean = str(clean_text or "")[:4000]
    if not raw and not clean:
        return None
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB, timeout=5) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS ses_transcripts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at REAL NOT NULL,
            source TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            clean_text TEXT NOT NULL,
            stt_provider TEXT NOT NULL,
            stt_ms INTEGER NOT NULL,
            cleaner_provider TEXT NOT NULL,
            cleaner_ms INTEGER NOT NULL
        )""")
        cursor = db.execute("""INSERT INTO ses_transcripts
            (created_at, source, raw_text, clean_text, stt_provider, stt_ms, cleaner_provider, cleaner_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (time.time(), str(source)[:30], raw, clean, str(stt_provider)[:80], int(stt_ms),
             str(cleaner_provider)[:80], int(cleaner_ms)))
        db.execute("""DELETE FROM ses_transcripts WHERE id NOT IN
            (SELECT id FROM ses_transcripts ORDER BY id DESC LIMIT ?)""", (LIMIT,))
        return int(cursor.lastrowid)


def listele(limit=50):
    limit = max(1, min(int(limit), LIMIT))
    if not DB.exists():
        return []
    with sqlite3.connect(DB, timeout=5) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM ses_transcripts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def sil_tumu():
    if not DB.exists():
        return 0
    with sqlite3.connect(DB, timeout=5) as db:
        cursor = db.execute("DELETE FROM ses_transcripts")
        return cursor.rowcount
