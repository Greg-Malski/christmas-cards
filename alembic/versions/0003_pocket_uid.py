"""Map local Christmas Card rows to Pocket Contacts UIDs."""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
revision = "0003_pocket_uid"
down_revision = "0002_archive_and_years"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("contacts", sa.Column("pocket_uid", sa.String(), nullable=True))

def downgrade() -> None:
    with op.batch_alter_table("contacts") as batch:
        batch.drop_column("pocket_uid")
