"""Read contact cards from Pocket Contacts into the local print companion."""
from __future__ import annotations
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from christmas_cards.database import migrate
from christmas_cards.models import ContactCategoryRow, ContactRow, MailingGroupMemberRow, ReceivedYearRow, SpouseSuggestionRow

def _get(base_url: str, token: str, path: str):
    url = base_url.rstrip("/") + path
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "X-Pocket-Source": "christmas-cards",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)

def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

def _address(card: dict) -> tuple[str, str, str, str, str, str]:
    addresses = card.get("addresses") or []
    chosen = next((a for a in addresses if any(a.get(k) for k in ("street", "city", "postcode", "region"))), {})
    street = " ".join(part for part in (chosen.get("street", ""), chosen.get("ext", "")) if part).strip()
    return (
        street,
        chosen.get("pobox", ""),
        chosen.get("city", ""),
        chosen.get("region", ""),
        chosen.get("postcode", ""),
        chosen.get("country", ""),
    )

def sync_from_pocket(database_url: str, base_url: str, token: str) -> int:
    migrate(database_url)
    listing = _get(base_url, token, "/api/v1/contacts?limit=5000&offset=0")
    summaries = listing.get("contacts", [])
    engine = create_engine(database_url, connect_args={"check_same_thread": False}, poolclass=NullPool)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    changed = 0
    contact_relations: dict[str, list[tuple[str, str]]] = {}
    with sessions() as session:
        for summary in summaries:
            contact_id = summary.get("id")
            uid = summary.get("uid")
            if not uid or not contact_id:
                continue
            detail = _get(base_url, token, f"/api/v1/contacts/{urllib.parse.quote(str(contact_id))}")
            card = detail.get("card") or {}
            contact_relations[uid] = [
                (str(relation.get("label", "")).strip().casefold(), str(relation.get("value", "")).strip())
                for relation in (card.get("related") or [])
                if str(relation.get("label", "")).strip() and str(relation.get("value", "")).strip()
            ]
            categories = tuple(sorted({str(x).strip() for x in (summary.get("categories") or card.get("categories") or []) if str(x).strip()}, key=str.casefold))
            name = card.get("fn") or summary.get("fn") or "Unnamed contact"
            line1, line2, city, region, postal, country = _address(card)
            row = session.scalar(select(ContactRow).where(ContactRow.pocket_uid == uid))
            now = _utcnow()
            if row is None:
                row = ContactRow(
                    pocket_uid=uid, name=name, line1=line1, line2=line2,
                    city=city, region=region, postal_code=postal, country=country,
                    archived=False, notes=card.get("note", "") or "", created_at=now, updated_at=now,
                )
                session.add(row)
            else:
                row.name = name
                row.line1 = line1
                row.line2 = line2
                row.city = city
                row.region = region
                row.postal_code = postal
                row.country = country
                row.notes = card.get("note", "") or ""
                row.updated_at = now
            current_labels = {item.category: item for item in list(row.categories)}
            for label, item in current_labels.items():
                if label not in categories:
                    row.categories.remove(item)
            for label in categories:
                if label not in current_labels:
                    row.categories.append(ContactCategoryRow(category=label))
            changed += 1
        contacts = session.scalars(select(ContactRow)).all()
        by_uid = {row.pocket_uid: row for row in contacts if row.pocket_uid}
        by_name = {}
        for row in contacts:
            by_name.setdefault(" ".join(row.name.casefold().split()), row)
        grouped_ids = {item.contact_id for item in session.scalars(select(MailingGroupMemberRow)).all()}
        existing = session.scalars(select(SpouseSuggestionRow)).all()
        existing_by_key = {}
        for item in existing:
            if item.related_contact_id:
                existing_by_key[("pair", min(item.contact_id, item.related_contact_id), max(item.contact_id, item.related_contact_id))] = item
            else:
                existing_by_key[("name", item.relation_label, item.contact_id, " ".join(item.related_name.casefold().split()))] = item
        seen = set()
        now = _utcnow()

        def compact_pair_name(names: list[str]) -> str:
            if len(names) == 2:
                first_a, _, last_a = names[0].rpartition(" ")
                first_b, _, last_b = names[1].rpartition(" ")
                if first_a and first_b and last_a.casefold() == last_b.casefold():
                    return f"{first_a} & {first_b} {last_a}"
            return " & ".join(names)

        def family_name(names: list[str]) -> str | None:
            surnames = [name.rsplit(" ", 1)[-1] for name in names if " " in name]
            if surnames and len({surname.casefold() for surname in surnames}) == 1:
                return f"The {surnames[0]} Family"
            return None

        for source_uid, relations in contact_relations.items():
            source = by_uid.get(source_uid)
            if source is None:
                continue
            for label, related_name in relations:
                if label != "spouse":
                    continue
                target = by_name.get(" ".join(related_name.casefold().split()))
                if target is not None and target.id != source.id:
                    key = ("pair", min(source.id, target.id), max(source.id, target.id))
                    if key in seen or source.id in grouped_ids or target.id in grouped_ids:
                        continue
                    seen.add(key)
                    names = [row.name for row in sorted((source, target), key=lambda row: row.name.casefold())]
                    all_relations = [item for uid in (source.pocket_uid, target.pocket_uid) for item in contact_relations.get(uid or "", [])]
                    all_labels = [item[0] for item in all_relations]
                    yes_family = any(label in {"spouse", "child"} and value.casefold() == "yes" for label, value in all_relations)
                    suggested_name = family_name([names[0]]) if yes_family else (family_name(names) if "child" in all_labels and "adult child" not in all_labels else compact_pair_name(names))
                    item = existing_by_key.get(key)
                    if item is None:
                        session.add(SpouseSuggestionRow(contact_id=min(source.id, target.id), related_contact_id=max(source.id, target.id), related_name=target.name, suggested_name=suggested_name, relation_label="spouse", status="pending", created_at=now, updated_at=now))
                    elif item.status == "pending" and item.suggested_name != suggested_name:
                        item.suggested_name = suggested_name
                        item.updated_at = now
                else:
                    key = ("name", "spouse", source.id, " ".join(related_name.casefold().split()))
                    if key in seen or source.id in grouped_ids:
                        continue
                    seen.add(key)
                    yes_family = any(label in {"spouse", "child"} and value.casefold() == "yes" for label, value in relations)
                    labels = [item[0] for item in relations]
                    suggested_name = family_name([source.name]) if yes_family else (family_name([source.name, related_name]) if "child" in labels and "adult child" not in labels else compact_pair_name(sorted([source.name, related_name], key=str.casefold)))
                    item = existing_by_key.get(key)
                    if item is None:
                        session.add(SpouseSuggestionRow(contact_id=source.id, related_contact_id=None, related_name=related_name, suggested_name=suggested_name, relation_label="spouse", status="pending", created_at=now, updated_at=now))
                    elif item.status == "pending" and item.suggested_name != suggested_name:
                        item.suggested_name = suggested_name
                        item.updated_at = now
        for source_uid, relations in contact_relations.items():
            source = by_uid.get(source_uid)
            if source is None or source.id in grouped_ids:
                continue
            if any(label == "spouse" for label, _ in relations):
                continue
            children = list(dict.fromkeys(value for label, value in relations if label == "child"))
            if not children:
                continue
            related_name = ", ".join(children)
            key = ("name", "child", source.id, " ".join(related_name.casefold().split()))
            if key in seen:
                continue
            seen.add(key)
            suggested_name = family_name([source.name]) or source.name
            item = existing_by_key.get(key)
            if item is None:
                session.add(SpouseSuggestionRow(contact_id=source.id, related_contact_id=None, related_name=related_name, suggested_name=suggested_name, relation_label="child", status="pending", created_at=now, updated_at=now))
            elif item.status == "pending" and item.suggested_name != suggested_name:
                item.suggested_name = suggested_name
                item.updated_at = now
        session.commit()
    engine.dispose()
    return changed
