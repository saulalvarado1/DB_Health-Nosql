"""Store observed access metadata without backfilling historical events."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0009"
down_revision = "20261205_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name, size in (
        ("client_ip", 45),
        ("channel", 16),
        ("browser", 24),
        ("device", 24),
        ("result", 16),
    ):
        op.add_column("audit_logs", sa.Column(name, sa.String(size), nullable=True))


def downgrade() -> None:
    for name in ("result", "device", "browser", "channel", "client_ip"):
        op.drop_column("audit_logs", name)
