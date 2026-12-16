"""Store the default name for spouse suggestions."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0008_suggestion_names"
down_revision = "0007_spouse_suggestions"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("spouse_suggestions", sa.Column("suggested_name", sa.String(), nullable=False, server_default=""))

def downgrade() -> None:
    op.drop_column("spouse_suggestions", "suggested_name")
