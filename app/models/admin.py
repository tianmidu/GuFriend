"""
管理员模型 — admins 表
"""

import enum

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class AdminRole(str, enum.Enum):
    """管理员角色"""
    SUPER_ADMIN = "super_admin"  # 超级管理员 — 拥有所有权限，可创建其他管理员
    ADMIN = "admin"  # 普通管理员 — 按权限字段控制


class Admin(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "admins"

    # 一对一关联用户
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    role: Mapped[AdminRole] = mapped_column(
        String(20), default=AdminRole.ADMIN, nullable=False
    )

    # 细粒度权限（超级管理员自动拥有全部，普通管理员按需分配）
    can_manage_intelligence: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", comment="情报管理权限"
    )
    can_manage_purchase: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", comment="帮抢管理权限"
    )
    can_push: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", comment="消息推送权限"
    )

    @property
    def is_super_admin(self) -> bool:
        return self.role == AdminRole.SUPER_ADMIN

    @property
    def all_permissions(self) -> dict:
        """返回所有权限的字典（key 用英文，避免编码问题）"""
        if self.is_super_admin:
            return {"intel": True, "purchase": True, "push": True, "admin": True}
        return {
            "intel": self.can_manage_intelligence,
            "purchase": self.can_manage_purchase,
            "push": self.can_push,
            "admin": False,
        }

    def __repr__(self) -> str:
        return f"<Admin role={self.role}>"
