# -*- coding: utf-8 -*-
"""Sistem metni ve konuşma geçmişi için sabit bağlam sınırları."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import router  # noqa: E402
from prompts.builder import sistem_metni  # noqa: E402


def test_history_keeps_recent_context_under_character_budget():
    history = [
        {"role": "user", "content": "Eski soru " + "a" * 5000},
        {"role": "assistant", "content": "Eski yanıt " + "b" * 5000},
        {"role": "user", "content": "Son istek"},
        {"role": "assistant", "content": "Son yanıt"},
    ]
    kept = router.gecmisi_sinirla(history, max_karakter=1200)
    assert sum(len(x["content"]) for x in kept) <= 1200
    assert kept[-1]["content"] == "Son yanıt"
    assert kept[-2]["content"] == "Son istek"


def test_model_context_metadata_sets_smaller_history_budget_and_unknown_uses_default():
    small = {"model_meta": {"baglam": 2048}}
    large = {"model_meta": {"baglam": 32768}}
    unknown = {"model_meta": {"baglam": None}}
    small_budget = router._model_gecmis_butcesi(small, "system", "message", 400)
    large_budget = router._model_gecmis_butcesi(large, "system", "message", 400)
    assert 0 < small_budget < large_budget <= router.GECMIS_MAX_KARAKTER
    assert router._model_gecmis_butcesi(unknown, "system", "message", 400) == router.GECMIS_MAX_KARAKTER
    assert router.gecmisi_sinirla([{"role": "user", "content": "geçmiş"}], 0) == []


def test_compact_system_prompt_preserves_policy_and_reduces_repeated_context(monkeypatch):
    message = "Bu modülü analiz et ve düzelt"
    compact = sistem_metni(message=message, behavior_class="muhendislik")
    monkeypatch.setenv("EMBER_PROMPT_VERBOSE", "1")
    detailed = sistem_metni(message=message, behavior_class="muhendislik")
    assert "KİMLİK VE TEMSİL POLİTİKASI" in compact
    assert "EMBER GÜVENLİK POLİTİKASI" in compact
    assert "GERÇEK YETENEK DURUMU" in compact
    assert "AKTİF MOD: MÜHENDİSLİK" in compact
    assert len(compact) < len(detailed) * 0.7
