"""Add feishu_message_id to messages for dedup

Revision ID: 002
Revises: 001
Create Date: 2026-05-19
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column("feishu_message_id", sa.String(128), nullable=True, unique=True),
    )


def downgrade() -> None:
    op.drop_column("messages", "feishu_message_id")
