"""Can set phone_number to Null

Revision ID: 1b1029a6fe52
Revises: 7d01eaa98641
Create Date: 2025-09-29 18:41:16.155448

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1b1029a6fe52'
down_revision: Union[str, Sequence[str], None] = '7d01eaa98641'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # SQLite doesn't support ALTER COLUMN for nullable changes
    with op.batch_alter_table('users') as batch_op:
        batch_op.alter_column('phone_number', nullable=True)
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # SQLite doesn't support ALTER COLUMN for nullable changes
    with op.batch_alter_table('users') as batch_op:
        batch_op.alter_column('phone_number', nullable=False)
    # ### end Alembic commands ###
