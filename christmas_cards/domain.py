"""Mailing addresses and the people they belong to."""

from __future__ import annotations

import re

_OMITTED_COUNTRIES = {
    "us",
    "usa",
    "u.s.",
    "u.s.a.",
    "united states",
    "united states of america",
}


def _optional(value: str | None) -> str:
    return (value or "").strip()


def _require(value: str | None, message: str) -> str:
    cleaned = _optional(value)
    if not cleaned:
        raise ValueError(message)
    return cleaned


def _card_years(values: object) -> tuple[int, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (tuple, list, set, frozenset)):
        raise TypeError("Card years must be a collection of years.")
    years: list[int] = []
    for year in values:
        if isinstance(year, bool) or not isinstance(year, int):
            raise TypeError("A card year must be a whole number.")
        if year < 1900 or year > 2100:
            raise ValueError("A card year must be from 1900 through 2100.")
        years.append(year)
    return tuple(sorted(set(years)))


class MailingAddress:
    """A name and postal address, ready to print on a label."""

    def __init__(
        self,
        name: str,
        line1: str,
        city: str,
        postal_code: str,
        *,
        line2: str = "",
        region: str = "",
        country: str = "",
        complete: bool = True,
    ) -> None:
        self._name = _require(name, "A name is required.")
        if complete:
            self._line1 = _require(line1, "A street address is required.")
            self._city = _require(city, "A city is required.")
            self._postal_code = _require(postal_code, "A postal code is required.")
        else:
            self._line1 = _optional(line1)
            self._city = _optional(city)
            self._postal_code = _optional(postal_code)
        self._line2 = _optional(line2)
        self._region = _optional(region)
        self._country = _optional(country)

    @property
    def Name(self) -> str:
        return self._name

    @property
    def Line1(self) -> str:
        return self._line1

    @property
    def Line2(self) -> str:
        return self._line2

    @property
    def City(self) -> str:
        return self._city

    @property
    def Region(self) -> str:
        return self._region

    @property
    def PostalCode(self) -> str:
        return self._postal_code

    @property
    def Country(self) -> str:
        return self._country

    @property
    def HasAddress(self) -> bool:
        return bool(self._line1 and self._city and self._postal_code)

    @property
    def StreetLine(self) -> str:
        if self._line2:
            return f"{self._line1}, {self._line2}"
        return self._line1

    @property
    def CityLine(self) -> str:
        if self._region:
            return f"{self._city}, {self._region} {self._postal_code}".strip()
        return f"{self._city} {self._postal_code}".strip()

    @property
    def LabelLines(self) -> list[str]:
        lines = [self._name]
        address_lines = []
        street = self._line1.strip()
        line2 = self._line2.strip()
        care_match = re.search(r"\s+c/o\s+", street, flags=re.IGNORECASE)
        if care_match:
            street, care_of = street[:care_match.start()].strip(), street[care_match.end():].strip()
            if care_of:
                address_lines.append(f"c/o {care_of}")
        unit_match = re.search(r"\s+(?P<label>Apt(?:artment)?|Unit|Suites?|Ste\.?|#)\s*#?\s*(?P<number>[\w-]+(?:\s*&\s*[\w-]+)?)\s*$", street, flags=re.IGNORECASE)
        if unit_match:
            street, unit = street[:unit_match.start()].strip(), f"{unit_match.group('label')} {unit_match.group('number')}"
        else:
            unit = ""
        if street:
            address_lines.append(street)
        if unit:
            address_lines.append(unit)
        if line2:
            address_lines.append(line2)
        lines.extend(address_lines)
        if self.CityLine:
            lines.append(self.CityLine)
        if self._country.casefold() not in _OMITTED_COUNTRIES and self._country:
            lines.append(self._country)
        return lines

    @property
    def AddressSummary(self) -> str:
        if not self.HasAddress:
            return "No address yet"
        return f"{self.StreetLine}, {self.CityLine}"


class Contact(MailingAddress):
    """Someone who may receive a Christmas card."""

    def __init__(
        self,
        name: str,
        line1: str,
        city: str,
        postal_code: str,
        *,
        line2: str = "",
        region: str = "",
        country: str = "",
        received_years: tuple[int, ...] | list[int] | set[int] | frozenset[int] = (),
        archived: bool = False,
        notes: str = "",
        categories: tuple[str, ...] | list[str] | set[str] = (),
        id: int | None = None,
    ) -> None:
        super().__init__(
            name,
            line1,
            city,
            postal_code,
            line2=line2,
            region=region,
            country=country,
            complete=False,
        )
        if not isinstance(archived, bool):
            raise TypeError("Archived must be true or false.")
        if id is not None and (isinstance(id, bool) or not isinstance(id, int) or id < 1):
            raise ValueError("A saved address is required.")
        self._received_years = _card_years(received_years)
        self._archived = archived
        self._notes = _optional(notes)
        self._categories = tuple(sorted({str(item).strip() for item in categories if str(item).strip()}, key=str.casefold))
        self._id = id

    @property
    def Id(self) -> int | None:
        return self._id

    @property
    def LastName(self) -> str:
        return self._name.split()[-1].strip(".,")

    @property
    def ReceivedYears(self) -> tuple[int, ...]:
        return self._received_years

    @property
    def Archived(self) -> bool:
        return self._archived

    @property
    def Notes(self) -> str:
        return self._notes

    @property
    def Categories(self) -> tuple[str, ...]:
        return self._categories

    def with_changes(self, **changes: object) -> Contact:
        values: dict[str, object] = {
            "name": self.Name,
            "line1": self.Line1,
            "city": self.City,
            "postal_code": self.PostalCode,
            "line2": self.Line2,
            "region": self.Region,
            "country": self.Country,
            "received_years": self.ReceivedYears,
            "archived": self.Archived,
            "notes": self.Notes,
            "categories": self.Categories,
            "id": self.Id,
        }
        values.update(changes)
        return Contact(**values)  # type: ignore[arg-type]
