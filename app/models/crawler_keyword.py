"""Manual crawler search keywords."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin


class CrawlerKeyword(Base, UUIDMixin, TimestampMixin):
    """Admin-managed keyword used by crawler search."""

    __tablename__ = "crawler_keywords"

    crawler_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    keyword: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<CrawlerKeyword {self.crawler_name}:{self.keyword}>"
