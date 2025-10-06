"""Can set StudentID to Null

Revision ID: 7d01eaa98641
Revises: 6d588c07c776
Create Date: 2025-09-29 16:30:33.813948

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7d01eaa98641'
down_revision: Union[str, Sequence[str], None] = '6d588c07c776'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # SQLite doesn't support ALTER COLUMN for nullable changes
    # We need to recreate the table
    with op.batch_alter_table('users') as batch_op:
        batch_op.alter_column('student_id', nullable=True)
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # SQLite doesn't support ALTER COLUMN for nullable changes
    with op.batch_alter_table('users') as batch_op:
        batch_op.alter_column('student_id', nullable=False)
    # ### end Alembic commands ###
