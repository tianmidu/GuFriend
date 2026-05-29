"""
采集日志模型 — crawl_logs 表
记录每次爬虫任务的执行情况，用于监控和排错。
"""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import UUIDMixin


class CrawlStatus(str, enum.Enum):
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    STOPPED = "stopped"


class CrawlLog(Base, UUIDMixin):
    """采集日志表 — 不继承 TimestampMixin，使用独立的开始/结束时间"""

    __tablename__ = "crawl_logs"

    source: Mapped[str] = mapped_column(String(20), nullable=False, comment="采集平台")
    status: Mapped[CrawlStatus] = mapped_column(
        String(20), default=CrawlStatus.RUNNING, nullable=False
    )
    items_found: Mapped[int] = mapped_column(Integer, default=0, comment="发现条目数")
    items_new: Mapped[int] = mapped_column(Integer, default=0, comment="新增条目数")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    def __repr__(self) -> str:
        return f"<CrawlLog {self.source} [{self.status}]>"
