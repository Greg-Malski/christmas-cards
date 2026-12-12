import pytest

from christmas_cards.book import AddressBook
from christmas_cards.database import sqlite_url


@pytest.fixture
def database_url(tmp_path, monkeypatch):
    url = sqlite_url(tmp_path / "cards.db")
    monkeypatch.setenv("CARDS_DATABASE_URL", url)
    return url


@pytest.fixture
def book(database_url):
    return AddressBook(database_url)
