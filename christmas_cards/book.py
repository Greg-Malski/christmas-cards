"""Save and retrieve Christmas card addresses."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import selectinload, sessionmaker
from sqlalchemy.pool import NullPool

from christmas_cards.database import migrate
from christmas_cards.domain import Contact, MailingAddress
from christmas_cards.models import ContactCategoryRow, ContactRow, MailingGroupMemberRow, MailingGroupRow, MailingGroupYearRow, ReceivedYearRow, ReturnAddressRow, SpouseSuggestionRow


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _compact_pair_name(names: list[str]) -> str:
    if len(names) == 2:
        first_a, _, last_a = names[0].rpartition(" ")
        first_b, _, last_b = names[1].rpartition(" ")
        if first_a and first_b and last_a.casefold() == last_b.casefold():
            return f"{first_a} & {first_b} {last_a}"
    return " & ".join(names)


def _contact_from_row(row: ContactRow) -> Contact:
    return Contact(
        name=row.name,
        line1=row.line1,
        city=row.city,
        postal_code=row.postal_code,
        line2=row.line2,
        region=row.region,
        country=row.country,
        received_years=tuple(item.year for item in row.received_years),
        archived=bool(row.archived),
        notes=row.notes,
        categories=tuple(item.category for item in row.categories),
        id=row.id,
    )


def _replace_years(row: ContactRow, years: tuple[int, ...]) -> None:
    wanted = set(years)
    current = {item.year: item for item in list(row.received_years)}
    for year, item in current.items():
        if year not in wanted:
            row.received_years.remove(item)
    for year in years:
        if year not in current:
            row.received_years.append(ReceivedYearRow(year=year))


def _replace_categories(row: ContactRow, categories: tuple[str, ...]) -> None:
    wanted = set(categories)
    current = {item.category: item for item in list(row.categories)}
    for category, item in current.items():
        if category not in wanted:
            row.categories.remove(item)
    for category in categories:
        if category not in current:
            row.categories.append(ContactCategoryRow(category=category))


def _address_from_row(row: ReturnAddressRow) -> MailingAddress:
    return MailingAddress(
        name=row.name,
        line1=row.line1,
        city=row.city,
        postal_code=row.postal_code,
        line2=row.line2,
        region=row.region,
        country=row.country,
    )


def _haystack(contact: Contact) -> str:
    return " ".join(
        [
            contact.Name,
            contact.Line1,
            contact.Line2,
            contact.City,
            contact.Region,
            contact.PostalCode,
            contact.Country,
            contact.Notes,
            " ".join(contact.Categories),
        ]
    ).casefold()


class AddressBook:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        migrate(database_url)
        self._engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=NullPool,
        )
        self._sessions = sessionmaker(bind=self._engine, expire_on_commit=False)

    @property
    def DatabaseUrl(self) -> str:
        return self._database_url

    def add_contact(self, contact: Contact) -> Contact:
        now = _utcnow()
        with self._sessions() as session:
            row = ContactRow(
                name=contact.Name,
                line1=contact.Line1,
                line2=contact.Line2,
                city=contact.City,
                region=contact.Region,
                postal_code=contact.PostalCode,
                country=contact.Country,
                archived=contact.Archived,
                notes=contact.Notes,
                created_at=now,
                updated_at=now,
            )
            _replace_years(row, contact.ReceivedYears)
            _replace_categories(row, contact.Categories)
            session.add(row)
            session.commit()
            return _contact_from_row(row)

    def update_contact(self, contact: Contact) -> Contact:
        if contact.Id is None:
            raise ValueError("A saved address is required.")
        with self._sessions() as session:
            row = session.get(ContactRow, contact.Id)
            if row is None:
                raise LookupError(f"No address with id {contact.Id}.")
            row.name = contact.Name
            row.line1 = contact.Line1
            row.line2 = contact.Line2
            row.city = contact.City
            row.region = contact.Region
            row.postal_code = contact.PostalCode
            row.country = contact.Country
            row.archived = contact.Archived
            row.notes = contact.Notes
            row.updated_at = _utcnow()
            group_member = session.scalar(select(MailingGroupMemberRow).where(MailingGroupMemberRow.contact_id == contact.Id))
            if group_member is not None:
                member_ids = session.scalars(select(MailingGroupMemberRow.contact_id).where(MailingGroupMemberRow.group_id == group_member.group_id)).all()
                for member_id in member_ids:
                    member_row = session.get(ContactRow, member_id)
                    if member_row is not None:
                        _replace_years(member_row, contact.ReceivedYears)
            else:
                _replace_years(row, contact.ReceivedYears)
            _replace_categories(row, contact.Categories)
            session.commit()
            return _contact_from_row(row)

    def set_archived(self, contact_id: int, archived: bool) -> Contact:
        if not isinstance(archived, bool):
            raise TypeError("Archived must be true or false.")
        contact = self.get_contact(contact_id)
        return self.update_contact(contact.with_changes(archived=archived))

    def get_contact(self, contact_id: int) -> Contact:
        with self._sessions() as session:
            row = session.get(ContactRow, contact_id)
            if row is None:
                raise LookupError(f"No address with id {contact_id}.")
            return _contact_from_row(row)

    def list_contacts(
        self,
        *,
        query: str | None = None,
        year: int | None = None,
        received: bool | None = None,
        category: str | None = None,
        archived: bool = False,
    ) -> list[Contact]:
        with self._sessions() as session:
            rows = session.scalars(
                select(ContactRow)
                .options(selectinload(ContactRow.received_years), selectinload(ContactRow.categories))
                .where(ContactRow.archived.is_(archived))
            ).all()
            contacts = [_contact_from_row(row) for row in rows]
        if query and query.strip():
            needle = query.strip().casefold()
            contacts = [contact for contact in contacts if needle in _haystack(contact)]
        if year is not None:
            contacts = [contact for contact in contacts if year in contact.ReceivedYears]
        elif received is not None:
            contacts = [contact for contact in contacts if bool(contact.ReceivedYears) is received]
        if category:
            wanted = category.casefold()
            contacts = [contact for contact in contacts if any(label.casefold() == wanted for label in contact.Categories)]
        contacts.sort(key=lambda contact: (contact.LastName.casefold(), contact.Name.casefold(), contact.Id or 0))
        return contacts

    def spouse_suggestions(self) -> list[dict]:
        with self._sessions() as session:
            rows = session.scalars(select(SpouseSuggestionRow).where(SpouseSuggestionRow.status == "pending").order_by(SpouseSuggestionRow.created_at, SpouseSuggestionRow.id)).all()
            result = []
            for row in rows:
                contact = session.get(ContactRow, row.contact_id)
                related = session.get(ContactRow, row.related_contact_id) if row.related_contact_id else None
                if contact is not None:
                    result.append({"id": row.id, "contact_id": row.contact_id, "contact_name": contact.name, "related_contact_id": row.related_contact_id, "related_name": related.name if related else row.related_name, "suggested_name": row.suggested_name or ""})
            return result

    def rename_spouse_suggestion(self, suggestion_id: int, name: str) -> None:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("A suggested mailing name is required.")
        with self._sessions() as session:
            suggestion = session.get(SpouseSuggestionRow, suggestion_id)
            if suggestion is None or suggestion.status != "pending":
                raise LookupError("That suggestion is no longer available.")
            suggestion.suggested_name = cleaned
            suggestion.updated_at = _utcnow()
            session.commit()

    def accept_spouse_suggestion(self, suggestion_id: int) -> dict:
        with self._sessions() as session:
            suggestion = session.get(SpouseSuggestionRow, suggestion_id)
            if suggestion is None or suggestion.status != "pending":
                raise LookupError("That suggestion is no longer available.")
            ids = [suggestion.contact_id]
            if suggestion.related_contact_id:
                ids.append(suggestion.related_contact_id)
            ids = sorted(set(ids))
            existing = session.scalars(select(MailingGroupMemberRow).where(MailingGroupMemberRow.contact_id.in_(ids))).all()
            if existing:
                suggestion.status = "accepted"
                suggestion.updated_at = _utcnow()
                session.commit()
                return {"existing": True}
            contacts = session.scalars(select(ContactRow).where(ContactRow.id.in_(ids))).all()
            names = [row.name for row in sorted(contacts, key=lambda row: row.name.casefold())]
            if len(names) == 1 and suggestion.related_name:
                names.append(suggestion.related_name)
            now = _utcnow()
            group = MailingGroupRow(name=suggestion.suggested_name or _compact_pair_name(names), additional_names="", created_at=now, updated_at=now)
            group.members = [MailingGroupMemberRow(contact_id=contact_id) for contact_id in ids]
            session.add(group)
            suggestion.status = "accepted"
            suggestion.updated_at = now
            session.commit()
            return {"name": group.name, "member_ids": ids}

    def dismiss_spouse_suggestion(self, suggestion_id: int) -> None:
        with self._sessions() as session:
            suggestion = session.get(SpouseSuggestionRow, suggestion_id)
            if suggestion is None or suggestion.status != "pending":
                raise LookupError("That suggestion is no longer available.")
            suggestion.status = "dismissed"
            suggestion.updated_at = _utcnow()
            session.commit()

    def mailing_groups(self) -> dict[int, dict]:
        with self._sessions() as session:
            groups = session.scalars(select(MailingGroupRow).options(selectinload(MailingGroupRow.members), selectinload(MailingGroupRow.sent_years))).all()
            result: dict[int, dict] = {}
            for group in groups:
                member_ids = sorted(member.contact_id for member in group.members)
                info = {"id": group.id, "name": group.name, "additional_names": group.additional_names, "member_ids": member_ids, "years": tuple(item.year for item in group.sent_years)}
                for contact_id in member_ids:
                    result[contact_id] = info
            return result

    def create_mailing_group(self, contact_ids: list[int], name: str | None = None, additional_names: str = "") -> dict:
        ids = sorted(set(contact_ids))
        if len(ids) < 1:
            raise ValueError("Choose at least one person for a mailing group.")
        with self._sessions() as session:
            contacts = session.scalars(select(ContactRow).where(ContactRow.id.in_(ids))).all()
            if len(contacts) != len(ids):
                raise LookupError("One or more selected contacts no longer exists.")
            existing = session.scalars(select(MailingGroupMemberRow).where(MailingGroupMemberRow.contact_id.in_(ids))).all()
            if existing:
                raise ValueError("One or more selected people already belong to a mailing group.")
            extra_names = "\n".join(line.strip() for line in additional_names.splitlines() if line.strip())
            sorted_names = [row.name for row in sorted(contacts, key=lambda row: row.name.casefold())]
            default_name = _compact_pair_name(sorted_names)
            now = _utcnow()
            group = MailingGroupRow(name=name.strip() if name and name.strip() else default_name, additional_names=extra_names, created_at=now, updated_at=now)
            group.members = [MailingGroupMemberRow(contact_id=contact_id) for contact_id in ids]
            session.add(group)
            session.commit()
            return {"id": group.id, "name": group.name, "member_ids": ids, "years": ()}

    def rename_mailing_group(self, group_id: int, name: str, additional_names: str = "") -> dict:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("A mailing group name is required.")
        extra_names = "\n".join(line.strip() for line in additional_names.splitlines() if line.strip())
        with self._sessions() as session:
            group = session.get(MailingGroupRow, group_id)
            if group is None:
                raise LookupError("That mailing group no longer exists.")
            group.name = cleaned
            group.additional_names = extra_names
            group.updated_at = _utcnow()
            session.commit()
            return {"id": group.id, "name": group.name, "additional_names": group.additional_names}

    def remove_mailing_group(self, group_id: int) -> None:
        with self._sessions() as session:
            group = session.get(MailingGroupRow, group_id)
            if group is None:
                raise LookupError("That mailing group no longer exists.")
            session.delete(group)
            session.commit()

    def label_lines_for_print(self, contact_ids: list[int]) -> list[list[str]]:
        groups = self.mailing_groups()
        contacts = self.expand_for_print(contact_ids)
        output = []
        for contact in contacts:
            lines = list(contact.LabelLines)
            group = groups.get(contact.Id)
            if group:
                lines[0] = group["name"]
            output.append(lines)
        return output

    def expand_for_print(self, contact_ids: list[int]) -> list[Contact]:
        requested = list(dict.fromkeys(contact_ids))
        groups = self.mailing_groups()
        expanded: list[int] = []
        for contact_id in requested:
            group = groups.get(contact_id)
            expanded.append(min(group["member_ids"]) if group else contact_id)
        contacts = {contact.Id: contact for contact in self.list_contacts()}
        return [contacts[contact_id] for contact_id in dict.fromkeys(expanded) if contact_id in contacts]

    def get_return_address(self) -> MailingAddress | None:
        with self._sessions() as session:
            row = session.get(ReturnAddressRow, 1)
            if row is None:
                return None
            return _address_from_row(row)

    def set_return_address(self, address: MailingAddress) -> MailingAddress:
        with self._sessions() as session:
            row = session.get(ReturnAddressRow, 1)
            if row is None:
                row = ReturnAddressRow(id=1, updated_at=_utcnow(), name="", line1="", city="", postal_code="")
                session.add(row)
            row.name = address.Name
            row.line1 = address.Line1
            row.line2 = address.Line2
            row.city = address.City
            row.region = address.Region
            row.postal_code = address.PostalCode
            row.country = address.Country
            row.updated_at = _utcnow()
            session.commit()
            return _address_from_row(row)
