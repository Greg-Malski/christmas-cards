import pytest

from christmas_cards.book import AddressBook
from christmas_cards.database import sqlite_url
from christmas_cards.domain import Contact, MailingAddress


def sample(
    name="The Chen Family",
    *,
    received_years=(2024, 2026),
    line1="48 Birch Ave",
    city="Ann Arbor",
) -> Contact:
    return Contact(
        name=name,
        line1=line1,
        line2="Apt 2",
        city=city,
        region="MI",
        postal_code="48104",
        received_years=received_years,
        notes="page 3",
    )


def test_database_path_may_contain_spaces(tmp_path):
    folder = tmp_path / "Christmas Card"
    book = AddressBook(sqlite_url(folder / "cards.db"))

    saved = book.add_contact(sample())

    assert saved.Id == 1
    assert (folder / "cards.db").exists()


def test_add_list_get_update_and_archive(book):
    saved = book.add_contact(sample())
    assert saved.Id == 1
    assert saved.ReceivedYears == (2024, 2026)
    assert saved.Archived is False

    again = book.get_contact(1)
    assert again.LabelLines == saved.LabelLines
    assert again.Notes == "page 3"

    updated = again.with_changes(name="The Chen Household", received_years=(2025,))
    book.update_contact(updated)
    assert book.get_contact(1).Name == "The Chen Household"
    assert book.get_contact(1).ReceivedYears == (2025,)

    book.set_archived(1, True)
    assert book.list_contacts() == []
    archived = book.list_contacts(archived=True)
    assert [contact.Name for contact in archived] == ["The Chen Household"]
    assert archived[0].ReceivedYears == (2025,)

    restored = book.set_archived(1, False)
    assert restored.Archived is False
    assert book.list_contacts()[0].Name == "The Chen Household"


def test_contacts_are_sorted_by_last_name_and_can_be_filtered(book):
    book.add_contact(sample("Zoe Abbot", received_years=(), line1="9 Oak St", city="Troy"))
    book.add_contact(sample("amy Ng", received_years=(2026,)))
    book.add_contact(sample("Mike Alden", received_years=(), line1="2 Oak St", city="Troy"))
    book.add_contact(sample("Lou Alden", received_years=(), line1="1 Oak St", city="Troy"))

    names = [contact.Name for contact in book.list_contacts()]
    assert names == ["Zoe Abbot", "Lou Alden", "Mike Alden", "amy Ng"]

    received = book.list_contacts(received=True)
    assert [contact.Name for contact in received] == ["amy Ng"]

    missed = book.list_contacts(received=False)
    assert [contact.Name for contact in missed] == ["Zoe Abbot", "Lou Alden", "Mike Alden"]

    one_year = book.list_contacts(year=2026)
    assert [contact.Name for contact in one_year] == ["amy Ng"]

    found = book.list_contacts(query="OAK")
    assert [contact.Name for contact in found] == ["Zoe Abbot", "Lou Alden", "Mike Alden"]

    noted = book.list_contacts(query="page 3")
    assert len(noted) == 4


def test_reopen_keeps_contacts(database_url):
    AddressBook(database_url).add_contact(sample())

    reopened = AddressBook(database_url)

    assert reopened.list_contacts()[0].Name == "The Chen Family"


def test_missing_contact_and_update_without_an_id(book):
    with pytest.raises(LookupError):
        book.set_archived(9, True)
    with pytest.raises(ValueError):
        book.update_contact(sample())


def test_return_address_round_trip(book):
    assert book.get_return_address() is None

    book.set_return_address(
        MailingAddress(
            name="The Quinn Household",
            line1="1 Main St",
            city="Troy",
            region="MI",
            postal_code="48083",
        )
    )

    address = book.get_return_address()
    assert address is not None
    assert address.LabelLines == [
        "The Quinn Household",
        "1 Main St",
        "Troy, MI 48083",
    ]

    book.set_return_address(
        MailingAddress(
            name="Quinn",
            line1="2 Main St",
            city="Troy",
            region="MI",
            postal_code="48084",
        )
    )
    assert book.get_return_address().Line1 == "2 Main St"
