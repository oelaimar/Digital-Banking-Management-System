"""fix accounts type and status

Revision ID: b2f00e3a1574
Revises: 06ea1e4e3d47
Create Date: 2026-12-17 14:59:43.061702

"""
from sqlalchemy.dialects import postgresql
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2f00e3a1574'
down_revision: Union[str, Sequence[str], None] = '06ea1e4e3d47'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE TYPE account_type AS ENUM ('CURRENT', 'SAVINGS')")
    op.execute(
        "ALTER TABLE accounts ALTER COLUMN type TYPE account_type USING type::text::account_type"
    )
    op.add_column(
        "accounts",
        sa.Column(
            "status",
            postgresql.ENUM("ACTIVE", "BLOCKED", name="account_status", create_type=False),
            nullable=False,
            server_default="ACTIVE",
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    pass
