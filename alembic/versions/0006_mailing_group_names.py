"""Add optional additional envelope names to mailing groups."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0006_mailing_group_names"
down_revision = "0005_mailing_groups"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("mailing_groups", sa.Column("additional_names", sa.String(), nullable=False, server_default=""))

def downgrade() -> None:
    op.drop_column("mailing_groups", "additional_names")
