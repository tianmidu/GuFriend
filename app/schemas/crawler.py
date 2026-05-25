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
