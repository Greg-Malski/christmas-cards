import pytest

from christmas_cards.book import AddressBook
from christmas_cards.database import sqlite_url
from christmas_cards.web import create_app


@pytest.fixture
def database_url(tmp_path, monkeypatch):
    url = sqlite_url(tmp_path / "cards.db")
    monkeypatch.setenv("CARDS_DATABASE_URL", url)
    return url


@pytest.fixture
def book(database_url):
    return AddressBook(database_url)


@pytest.fixture
def client(database_url):
    app = create_app(database_url)
    app.config["TESTING"] = True
    return app.test_client()
