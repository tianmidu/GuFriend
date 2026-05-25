"""
ORM 基类
-------
所有数据库模型继承此模块提供的 Base 和 TimestampMixin。
- Base: SQLAlchemy 声明式基类
- TimestampMixin: 自动管理 created_at / updated_at
- UUIDMixin: UUID 主键（SQLite/PostgreSQL 通用）
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UUIDMixin:
    """
    UUID 主键混入类
    SQLAlchemy 2.0 的 Uuid 类型自动适配：
      - SQLite → 存为字符串
      - PostgreSQL → 存为原生 UUID
    """

    id: Mapped[str] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
        sort_order=-100,  # 让 id 列始终排在最前面
    )


class TimestampMixin:
    """时间戳混入类 — 自动记录创建和更新时间"""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),  # 数据库端默认值
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),  # 更新时自动刷新
        nullable=False,
    )
