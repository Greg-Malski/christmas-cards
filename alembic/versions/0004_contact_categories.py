"""Store Pocket Contacts labels for filtering."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0004_contact_categories"
down_revision = "0003_pocket_uid"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "contact_categories",
        sa.Column("contact_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("contact_id", "category"),
    )

def downgrade() -> None:
    op.drop_table("contact_categories")
