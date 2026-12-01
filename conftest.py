"""Tests use a temporary in-memory keyring; real Windows credentials are never touched."""
import pytest
import apiler


class BellekKeyring:
    priority = 1

    def __init__(self):
        self.data = {}

    def get_keyring(self):
        return self

    def set_password(self, service, username, password):
        self.data[(service, username)] = password

    def get_password(self, service, username):
        return self.data.get((service, username))

    def delete_password(self, service, username):
        self.data.pop((service, username), None)


@pytest.fixture(autouse=True)
def gecici_keyring(monkeypatch):
    monkeypatch.setattr(apiler, "_keyring", BellekKeyring())
    # Eski testler araç katmanından habersiz çalışır; araç testleri bunu kendi içinde açar.
    monkeypatch.setenv("EMBER_ARACLAR", "0")
