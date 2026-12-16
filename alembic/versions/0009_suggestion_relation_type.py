"""Record the relationship type for suggestions."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0009_suggestion_relation_type"
down_revision = "0008_suggestion_names"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("spouse_suggestions", sa.Column("relation_label", sa.String(), nullable=False, server_default="spouse"))

def downgrade() -> None:
    op.drop_column("spouse_suggestions", "relation_label")
