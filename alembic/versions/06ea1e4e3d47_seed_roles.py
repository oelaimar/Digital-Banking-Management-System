"""seed roles

Revision ID: 06ea1e4e3d47
Revises: 1295c5b1657c
Create Date: 2026-12-14 17:25:19.076196

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '06ea1e4e3d47'
down_revision: Union[str, Sequence[str], None] = '1295c5b1657c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("INSERT INTO roles (name) VALUES ('CLIENT'), ('MANAGER'), ('ADMIN')")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM roles")
