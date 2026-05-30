"""
Legacy purchase request model.

帮抢功能已从产品入口下线。本模型仅保留用于读取旧迁移/旧数据，避免
历史数据库无法加载。
"""

import enum

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class PurchaseStatus(str, enum.Enum):
    """帮抢状态流转：pending → accepted → processing → completed/failed/cancelled"""
    PENDING = "pending"  # 待处理
    ACCEPTED = "accepted"  # 已接单
    PROCESSING = "processing"  # 处理中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 已失败
    CANCELLED = "cancelled"  # 已取消


class PurchaseRequest(Base, UUIDMixin, TimestampMixin):
    """Legacy table kept for old data compatibility."""

    __tablename__ = "purchase_requests"

    # 发起用户
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 关联情报（可空 — 用户可能提交非情报来源的商品）
    intelligence_id: Mapped[str | None] = mapped_column(
        ForeignKey("intelligence_items.id", ondelete="SET NULL"), nullable=True
    )

    # 商品信息
    product_name: Mapped[str] = mapped_column(String(500), nullable=False)
    product_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # 联系方式
    contact_info: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="QQ/微信/手机"
    )

    # 备注
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    admin_notes: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="管理员内部备注"
    )

    # 状态
    status: Mapped[PurchaseStatus] = mapped_column(
        String(20), default=PurchaseStatus.PENDING, nullable=False, index=True
    )

    # 关联关系
    user: Mapped["User"] = relationship("User", back_populates="purchase_requests")

    def __repr__(self) -> str:
        return f"<PurchaseRequest {self.product_name[:30]} [{self.status}]>"
