"""Archive addresses and record card years.

Revision ID: 0002_archive_and_years
Revises: 0001_initial
Create Date: 2026-12-11

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_archive_and_years"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "contacts",
        sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )
    op.create_table(
        "received_years",
        sa.Column("contact_id", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("contact_id", "year"),
    )
    with op.batch_alter_table("contacts") as batch:
        batch.drop_column("received_card")


def downgrade() -> None:
    with op.batch_alter_table("contacts") as batch:
        batch.add_column(
            sa.Column("received_card", sa.Boolean(), nullable=False, server_default=sa.text("0"))
        )
    op.drop_table("received_years")
    with op.batch_alter_table("contacts") as batch:
        batch.drop_column("archived")
