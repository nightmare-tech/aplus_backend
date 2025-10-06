"""merge heads

Revision ID: 7bec3ab90bbb
Revises: 1b1029a6fe52, add_announcements_table
Create Date: 2025-10-06 10:52:27.394897

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7bec3ab90bbb'
down_revision: Union[str, Sequence[str], None] = ('1b1029a6fe52', 'add_announcements_table')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
