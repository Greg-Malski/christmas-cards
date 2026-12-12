import inspect

import pytest

from christmas_cards.domain import Contact, MailingAddress


def chen_family(**changes) -> Contact:
    values = {
        "name": "The Chen Family",
        "line1": "48 Birch Ave",
        "line2": "Apt 2",
        "city": "Ann Arbor",
        "region": "MI",
        "postal_code": "48104",
        "country": "USA",
        "received_years": (2026, 2024, 2026),
        "notes": "  page 3  ",
    }
    values.update(changes)
    return Contact(**values)


def test_contact_exposes_its_fields_as_properties():
    contact = chen_family()

    assert isinstance(inspect.getattr_static(Contact, "Name"), property)
    assert isinstance(inspect.getattr_static(Contact, "LastName"), property)
    assert isinstance(inspect.getattr_static(Contact, "ReceivedYears"), property)
    assert isinstance(inspect.getattr_static(Contact, "Archived"), property)
    assert isinstance(inspect.getattr_static(MailingAddress, "StreetLine"), property)
    assert isinstance(inspect.getattr_static(MailingAddress, "CityLine"), property)
    assert isinstance(inspect.getattr_static(MailingAddress, "LabelLines"), property)
    assert contact.StreetLine == "48 Birch Ave, Apt 2"
    assert contact.CityLine == "Ann Arbor, MI 48104"
    assert contact.Name == "The Chen Family"
    assert contact.LastName == "Family"
    assert chen_family(name="Sam & Jo Quinn").LastName == "Quinn"
    assert contact.Line1 == "48 Birch Ave"
    assert contact.Line2 == "Apt 2"
    assert contact.City == "Ann Arbor"
    assert contact.Region == "MI"
    assert contact.PostalCode == "48104"
    assert contact.Country == "USA"
    assert contact.ReceivedYears == (2024, 2026)
    assert contact.Archived is False
    assert contact.Notes == "page 3"
    assert contact.Id is None


def test_label_lines_omit_blank_lines_notes_and_united_states():
    contact = chen_family()

    assert contact.LabelLines == [
        "The Chen Family",
        "48 Birch Ave",
        "Apt 2",
        "Ann Arbor, MI 48104",
    ]
    assert "page 3" not in contact.LabelLines
    assert contact.AddressSummary == "48 Birch Ave, Apt 2, Ann Arbor, MI 48104"


def test_foreign_country_is_printed_and_a_missing_region_has_no_comma():
    contact = chen_family(
        line2="",
        city="Toronto",
        region="ON",
        postal_code="M5V 2T6",
        country="Canada",
    )

    assert contact.LabelLines == [
        "The Chen Family",
        "48 Birch Ave",
        "Toronto, ON M5V 2T6",
        "Canada",
    ]

    domestic = chen_family(line2="", region="", city="Paris", postal_code="75001", country="United States")
    assert domestic.LabelLines[-1] == "Paris 75001"


def test_a_person_can_be_saved_before_an_address_is_known():
    contact = Contact(name="Ada Quinn", line1="", city="", postal_code="")

    assert isinstance(inspect.getattr_static(Contact, "HasAddress"), property)
    assert contact.HasAddress is False
    assert contact.AddressSummary == "No address yet"
    assert contact.LabelLines == ["Ada Quinn"]


def test_required_address_fields_are_rejected_when_blank():
    with pytest_raises_value("A name is required."):
        chen_family(name="  ")
    with pytest_raises_value("A street address is required."):
        MailingAddress(name="Home", line1="", city="Ann Arbor", postal_code="48104")
    with pytest_raises_value("A city is required."):
        MailingAddress(name="Home", line1="1 Main St", city=" ", postal_code="48104")
    with pytest_raises_value("A postal code is required."):
        MailingAddress(name="Home", line1="1 Main St", city="Ann Arbor", postal_code="")


def test_with_changes_keeps_the_other_fields():
    flipped = chen_family().with_changes(received_years=(2025,), archived=True, id=3, name="The Chen Household")

    assert flipped.ReceivedYears == (2025,)
    assert flipped.Archived is True
    assert flipped.Id == 3
    assert flipped.Name == "The Chen Household"
    assert flipped.Line1 == "48 Birch Ave"
    assert flipped.Notes == "page 3"


def test_card_years_must_be_whole_numbers_in_range():
    with pytest_raises_value("A card year must be from 1900 through 2100."):
        chen_family(received_years=(1899,))
    with pytest.raises(TypeError):
        chen_family(received_years=(True,))


def pytest_raises_value(message):
    return pytest.raises(ValueError, match=message)
