"""Store Pocket Contacts spouse suggestions."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0007_spouse_suggestions"
down_revision = "0006_mailing_group_names"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("spouse_suggestions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contact_id", sa.Integer(), nullable=False),
        sa.Column("related_contact_id", sa.Integer(), nullable=True),
        sa.Column("related_name", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["related_contact_id"], ["contacts.id"], ondelete="CASCADE"),
    )

def downgrade() -> None:
    op.drop_table("spouse_suggestions")
