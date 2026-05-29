"""
爬虫管理相关 Schema
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class CrawlerConfigResponse(BaseModel):
    """爬虫配置响应"""

    id: uuid.UUID
    crawler_name: str
    is_enabled: bool
    interval_minutes: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class CrawlerConfigUpdate(BaseModel):
    """更新爬虫配置请求"""

    is_enabled: bool | None = None
    interval_minutes: int | None = Field(default=None, ge=1, le=1440)


class CrawlerRunResponse(BaseModel):
    """手动运行爬虫响应"""

    crawler_name: str
    raw_count: int
    saved_count: int
    preview: list[dict]
    error_message: str | None = None


class CrawlerActionResponse(BaseModel):
    """Crawler start/stop response."""

    crawler_name: str
    accepted: bool
    message: str


class CrawlerKeywordCreate(BaseModel):
    """Manual crawler keyword creation request."""

    crawler_name: str = Field(default="amiami", min_length=1, max_length=50)
    keyword: str = Field(min_length=1, max_length=100)


class CrawlerKeywordResponse(BaseModel):
    """Keyword shown in crawler management."""

    id: uuid.UUID | None = None
    crawler_name: str
    keyword: str
    source_type: str
    created_at: datetime | None = None


class CrawlLogResponse(BaseModel):
    """采集日志响应"""

    id: uuid.UUID
    source: str
    status: str
    items_found: int
    items_new: int
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}
