"""add intelligence status timestamps

Revision ID: 7b2b8f16c9d4
Revises: 12e52583b786
Create Date: 2026-05-31 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7b2b8f16c9d4"
down_revision: Union[str, None] = "12e52583b786"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table_name: str, column_name: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return any(column["name"] == column_name for column in inspector.get_columns(table_name))


def upgrade() -> None:
    if not _column_exists("intelligence_items", "published_at"):
        op.add_column(
            "intelligence_items",
            sa.Column("published_at", sa.DateTime(timezone=True), nullable=True, comment="首次发布时间"),
        )
    if not _column_exists("intelligence_items", "archived_at"):
        op.add_column(
            "intelligence_items",
            sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True, comment="归档时间"),
        )


def downgrade() -> None:
    if _column_exists("intelligence_items", "archived_at"):
        op.drop_column("intelligence_items", "archived_at")
    if _column_exists("intelligence_items", "published_at"):
        op.drop_column("intelligence_items", "published_at")
