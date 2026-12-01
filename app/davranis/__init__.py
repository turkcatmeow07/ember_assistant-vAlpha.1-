"""EMBER'in çok katmanlı davranış sistemi.

Sabit kimlik/konuşma sesi prompts/ana_metin.txt dosyasında kalır.
Bu paket her tur için operasyonel davranış profili ve ek talimat üretir.
"""
from .motor import DavranisProfili, davranis_profili, istem_eki, kisa_istem_eki
from .iletisim_profili import IletisimProfili, iletisim_profili

__all__ = ["DavranisProfili", "davranis_profili", "istem_eki", "kisa_istem_eki", "IletisimProfili", "iletisim_profili"]
