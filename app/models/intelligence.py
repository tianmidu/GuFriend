"""
情报模型 — intelligence_items 表
系统核心表，存储从各平台采集并经AI解析后的情报信息。
"""

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class IntelSource(str, enum.Enum):
    """情报来源平台"""
    AMIAMI = "amiami"
    WEIBO = "weibo"
    TAOBAO = "taobao"
    BILIBILI = "bilibili"
    OFFICIAL = "official"
    MANUAL = "manual"  # 手动录入


class IntelEventType(str, enum.Enum):
    """情报事件类型"""
    NEW_RELEASE = "new_release"  # 新品发售
    RESTOCK = "restock"  # 补货
    COLLAB = "collab"  # 联动
    POPUP = "popup"  # 快闪活动
    OTHER = "other"  # 其他


class IntelStatus(str, enum.Enum):
    """情报状态 — 工作流：draft → published → archived"""
    DRAFT = "draft"  # 草稿（待审核）
    PUBLISHED = "published"  # 已发布（用户可见）
    ARCHIVED = "archived"  # 已归档（过期）


class IntelligenceItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "intelligence_items"

    # 基本信息
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 图片列表 — JSONB 存储 ["url1", "url2"]
    images: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # 来源信息
    source: Mapped[IntelSource] = mapped_column(String(20), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    # 事件分类
    event_type: Mapped[IntelEventType] = mapped_column(
        String(20), default=IntelEventType.OTHER, nullable=False
    )

    # AI 提取的实体信息（可空，待人工补充）
    ip_name: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    character_name: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    shop_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    product_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # 发售时间（用于推送提醒）
    release_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # AI 解析标记
    ai_parsed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    # 发布状态
    status: Mapped[IntelStatus] = mapped_column(
        String(20), default=IntelStatus.DRAFT, nullable=False, index=True
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="首次发布时间"
    )
    archived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="归档时间"
    )

    def __repr__(self) -> str:
        return f"<Intelligence {self.source}:{self.title[:30]}>"
