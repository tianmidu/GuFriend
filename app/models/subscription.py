"""
订阅模型 — subscriptions 表
用户可订阅 IP、角色、店铺、关键词 四种维度的情报。
"""

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class SubscriptionType(str, enum.Enum):
    """订阅类型枚举 — 未来可扩展新维度"""

    IP = "ip"  # 订阅 IP（如"原神"）
    CHARACTER = "character"  # 订阅角色（如"芙宁娜"）
    SHOP = "shop"  # 订阅店铺（如"米哈游旗舰店"）
    KEYWORD = "keyword"  # 订阅关键词（如"生日系列"）


class Subscription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "subscriptions"

    # 关联用户
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 订阅类型
    sub_type: Mapped[SubscriptionType] = mapped_column(
        String(20), nullable=False
    )
    # 订阅值（如"原神"、"芙宁娜"等）
    sub_value: Mapped[str] = mapped_column(String(100), nullable=False)
    # 是否启用（支持暂停订阅而不删除）
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # 时间范围（可空。为空 = 不限制）
    time_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="订阅起始时间"
    )
    time_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="订阅终止时间"
    )

    # 关联关系
    user: Mapped["User"] = relationship("User", back_populates="subscriptions")

    def __repr__(self) -> str:
        return f"<Subscription {self.sub_type}:{self.sub_value}>"
