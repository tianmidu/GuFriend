"""add community admin permission

Revision ID: 12e52583b786
Revises: 8627d34fcd05
Create Date: 2026-05-29 15:18:36.413626
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '12e52583b786'
down_revision: Union[str, None] = '8627d34fcd05'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table_name: str, column_name: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return any(column["name"] == column_name for column in inspector.get_columns(table_name))


def upgrade() -> None:
    if not _column_exists("admins", "can_manage_community"):
        op.add_column(
            "admins",
            sa.Column(
                "can_manage_community",
                sa.Boolean(),
                server_default="0",
                nullable=False,
                comment="社区管理权限",
            ),
        )


def downgrade() -> None:
    if _column_exists("admins", "can_manage_community"):
        op.drop_column("admins", "can_manage_community")
