"""add_title_to_conversations

Revision ID: 2e34675f45bf
Revises: 002
Create Date: 2026-05-23 09:16:44.453261

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2e34675f45bf'
down_revision: Union[str, Sequence[str], None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("conversations", sa.Column("title", sa.String(128), nullable=True))


def downgrade() -> None:
    op.drop_column("conversations", "title")
