"""
用户模型 — users 表
"""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class User(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    # 用户名（登录凭证之一，唯一）
    username: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    # 邮箱（登录凭证之一，唯一，后续可做邮件通知）
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    # 密码哈希（bcrypt，不存明文）
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # 是否激活（管理员可禁用用户）
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # 关联关系（lazy="select" — 按需加载，避免不必要JOIN）
    subscriptions: Mapped[list["Subscription"]] = relationship(
        "Subscription", back_populates="user", lazy="select"
    )
    devices: Mapped[list["UserDevice"]] = relationship(
        "UserDevice", back_populates="user", lazy="select"
    )
    notifications: Mapped[list["PushNotification"]] = relationship(
        "PushNotification", back_populates="user", lazy="select"
    )
    purchase_requests: Mapped[list["PurchaseRequest"]] = relationship(
        "PurchaseRequest", back_populates="user", lazy="select"
    )

    def __repr__(self) -> str:
        return f"<User {self.username}>"
