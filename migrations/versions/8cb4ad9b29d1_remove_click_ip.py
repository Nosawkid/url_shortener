"""Remove stored IP values while retaining click events."""

from alembic import op
import sqlalchemy as sa

revision = "8cb4ad9b29d1"
down_revision = "f5fd465f3c3e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("clicks", "ip_hash")


def downgrade() -> None:
    # Original IPs cannot be recovered. Populate existing events with a marker.
    op.add_column("clicks", sa.Column(
        "ip_hash", sa.String(255), nullable=False, server_default="removed"
    ))
    op.alter_column("clicks", "ip_hash", server_default=None)
