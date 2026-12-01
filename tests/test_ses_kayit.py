# -*- coding: utf-8 -*-
"""Transcript eşlemesi ses içeriği almadan saklanır."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import ses_kayit  # noqa: E402


def test_raw_and_clean_transcripts_are_saved_without_audio(tmp_path, monkeypatch):
    db = tmp_path / "transcripts.db"
    monkeypatch.setattr(ses_kayit, "DB", db)
    ses_kayit.kaydet("ham", "temiz", "telefon", "vosk", 20, "ollama", 12)
    row = ses_kayit.listele()[0]
    assert row["raw_text"] == "ham"
    assert row["clean_text"] == "temiz"
    assert row["source"] == "telefon"
    assert not hasattr(row, "audio")
    assert ses_kayit.sil_tumu() == 1
    assert ses_kayit.listele() == []
