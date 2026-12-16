"""SQLite tables for the address book and mailing groups."""
from __future__ import annotations
from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class ContactRow(Base):
    __tablename__ = "contacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pocket_uid: Mapped[str | None] = mapped_column(String, nullable=True, unique=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    line1: Mapped[str] = mapped_column(String, nullable=False)
    line2: Mapped[str] = mapped_column(String, nullable=False, default="")
    city: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str] = mapped_column(String, nullable=False, default="")
    postal_code: Mapped[str] = mapped_column(String, nullable=False)
    country: Mapped[str] = mapped_column(String, nullable=False, default="")
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    received_years: Mapped[list[ReceivedYearRow]] = relationship(back_populates="contact", cascade="all, delete-orphan", order_by="ReceivedYearRow.year")
    categories: Mapped[list[ContactCategoryRow]] = relationship(back_populates="contact", cascade="all, delete-orphan", order_by="ContactCategoryRow.category")
    mailing_memberships: Mapped[list[MailingGroupMemberRow]] = relationship(back_populates="contact", cascade="all, delete-orphan")

class ReceivedYearRow(Base):
    __tablename__ = "received_years"
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    contact: Mapped[ContactRow] = relationship(back_populates="received_years")

class ContactCategoryRow(Base):
    __tablename__ = "contact_categories"
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True)
    category: Mapped[str] = mapped_column(String, primary_key=True)
    contact: Mapped[ContactRow] = relationship(back_populates="categories")

class MailingGroupRow(Base):
    __tablename__ = "mailing_groups"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    additional_names: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    members: Mapped[list[MailingGroupMemberRow]] = relationship(back_populates="group", cascade="all, delete-orphan")
    sent_years: Mapped[list[MailingGroupYearRow]] = relationship(back_populates="group", cascade="all, delete-orphan", order_by="MailingGroupYearRow.year")

class MailingGroupMemberRow(Base):
    __tablename__ = "mailing_group_members"
    group_id: Mapped[int] = mapped_column(ForeignKey("mailing_groups.id", ondelete="CASCADE"), primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True)
    group: Mapped[MailingGroupRow] = relationship(back_populates="members")
    contact: Mapped[ContactRow] = relationship(back_populates="mailing_memberships")

class MailingGroupYearRow(Base):
    __tablename__ = "mailing_group_years"
    group_id: Mapped[int] = mapped_column(ForeignKey("mailing_groups.id", ondelete="CASCADE"), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    group: Mapped[MailingGroupRow] = relationship(back_populates="sent_years")

class ReturnAddressRow(Base):
    __tablename__ = "return_address"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    line1: Mapped[str] = mapped_column(String, nullable=False)
    line2: Mapped[str] = mapped_column(String, nullable=False, default="")
    city: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str] = mapped_column(String, nullable=False, default="")
    postal_code: Mapped[str] = mapped_column(String, nullable=False)
    country: Mapped[str] = mapped_column(String, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

class SpouseSuggestionRow(Base):
    __tablename__ = "spouse_suggestions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False)
    related_contact_id: Mapped[int | None] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), nullable=True)
    related_name: Mapped[str] = mapped_column(String, nullable=False)
    suggested_name: Mapped[str] = mapped_column(String, nullable=False, default="")
    relation_label: Mapped[str] = mapped_column(String, nullable=False, default="spouse")
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
