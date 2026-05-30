"""
社区模块 Pydantic Schema
Phase 2 MVP 仅定义圈子与帖子协议。
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


PostType = Literal["unboxing", "showcase", "itabag", "cos"]


class PostCreate(BaseModel):
    """创建图文帖子请求。"""

    circle_id: uuid.UUID
    post_type: PostType = Field(description="unboxing / showcase / itabag / cos")
    title: str = Field(min_length=1, max_length=200)
    content: str | None = None
    media_urls: list[str] = Field(default_factory=list)


class CircleCreate(BaseModel):
    """创建圈子请求。"""

    name: str = Field(min_length=1, max_length=100)
    icon_url: str | None = Field(default=None, max_length=255)


class PostResponse(BaseModel):
    """帖子响应。"""

    id: uuid.UUID
    user_id: uuid.UUID
    circle_id: uuid.UUID
    post_type: str
    title: str
    content: str | None = None
    media_urls: list[str] = Field(default_factory=list)
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CircleResponse(BaseModel):
    """圈子响应。"""

    id: uuid.UUID
    name: str
    icon_url: str | None = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
