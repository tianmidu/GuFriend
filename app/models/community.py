"""
社区模块模型 — circles + posts 表
Phase 2 MVP 仅包含圈子和图文帖子，不包含评论、点赞、收藏、私信。
"""

from sqlalchemy import Boolean, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class Circle(Base, UUIDMixin, TimestampMixin):
    """圈子/IP 分类表。"""

    __tablename__ = "circles"

    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    icon_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False
    )

    def __repr__(self) -> str:
        return f"<Circle {self.name}>"


class Post(Base, UUIDMixin, TimestampMixin):
    """同好图文帖子表。"""

    __tablename__ = "posts"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    circle_id: Mapped[str] = mapped_column(
        ForeignKey("circles.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # MVP 固定分类：unboxing, showcase, itabag, cos
    post_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)

    # JSON 类型兼容 SQLite 和 PostgreSQL；实际存储图片 URL 列表。
    media_urls: Mapped[list | None] = mapped_column(JSON, default=list, nullable=True)

    # MVP 状态机：active 正常，banned 封禁。
    status: Mapped[str] = mapped_column(
        String(20), default="active", server_default="active", nullable=False, index=True
    )

    # 未来扩展槽，例如挂载情报 ID、展示配置等。
    ext_data: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)

    def __repr__(self) -> str:
        return f"<Post {self.post_type}:{self.title[:30]}>"
