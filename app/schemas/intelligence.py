"""
情报相关 Pydantic Schema
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class IntelligenceResponse(BaseModel):
    """情报列表/详情响应"""
    id: uuid.UUID
    title: str
    description: Optional[str] = None
    images: Optional[list] = None
    source: str
    source_url: Optional[str] = None
    event_type: str
    ip_name: Optional[str] = None
    character_name: Optional[str] = None
    shop_name: Optional[str] = None
    product_type: Optional[str] = None
    release_time: Optional[datetime] = None
    ai_confidence: Optional[float] = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class IntelligenceListResponse(BaseModel):
    """情报列表分页响应"""
    items: list[IntelligenceResponse]
    total: int
    page: int
    page_size: int


class IntelligenceUpdateRequest(BaseModel):
    """管理员修改情报请求 — 所有字段可选"""
    title: Optional[str] = None
    ip_name: Optional[str] = None
    character_name: Optional[str] = None
    shop_name: Optional[str] = None
    product_type: Optional[str] = None
    event_type: Optional[str] = None
    status: Optional[str] = Field(
        default=None, description="draft / published / archived"
    )
