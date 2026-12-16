"""Add mailing households."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0005_mailing_groups"
down_revision = "0004_contact_categories"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("mailing_groups", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_table("mailing_group_members", sa.Column("group_id", sa.Integer(), nullable=False), sa.Column("contact_id", sa.Integer(), nullable=False), sa.ForeignKeyConstraint(["group_id"], ["mailing_groups.id"], ondelete="CASCADE"), sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"), sa.PrimaryKeyConstraint("group_id", "contact_id"))
    op.create_table("mailing_group_years", sa.Column("group_id", sa.Integer(), nullable=False), sa.Column("year", sa.Integer(), nullable=False), sa.ForeignKeyConstraint(["group_id"], ["mailing_groups.id"], ondelete="CASCADE"), sa.PrimaryKeyConstraint("group_id", "year"))

def downgrade() -> None:
    op.drop_table("mailing_group_years")
    op.drop_table("mailing_group_members")
    op.drop_table("mailing_groups")
