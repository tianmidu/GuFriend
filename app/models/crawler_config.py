"""
爬虫配置模型 — crawler_configs 表
"""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class CrawlerConfig(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "crawler_configs"

    crawler_name: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, comment="爬虫名称"
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", comment="是否启用"
    )
    interval_minutes: Mapped[int] = mapped_column(
        default=30, server_default="30", comment="采集间隔（分钟），管理员可配置"
    )
