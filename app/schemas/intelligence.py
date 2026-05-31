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
    published_at: Optional[datetime] = None
    archived_at: Optional[datetime] = None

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


class IntelligenceCreateRequest(BaseModel):
    """管理员手动导入情报请求。"""

    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None
    source_url: Optional[str] = Field(default=None, max_length=2048)
    images: Optional[list[str]] = None
    event_type: str = Field(default="other", description="new_release / restock / collab / popup / other")
    ip_name: Optional[str] = Field(default=None, max_length=100)
    character_name: Optional[str] = Field(default=None, max_length=100)
    shop_name: Optional[str] = Field(default=None, max_length=200)
    product_type: Optional[str] = Field(default=None, max_length=100)


class AmiAmiHtmlImportRequest(BaseModel):
    """管理员从已打开的 AmiAmi 商品页 HTML 导入情报。"""

    html: str = Field(min_length=20, description="AmiAmi 搜索页或商品页 HTML")
    ip_name: Optional[str] = Field(default=None, max_length=100)
    event_type: Optional[str] = Field(
        default=None,
        description="可空；为空时系统根据页面内容推断，默认按新品处理",
    )


class AmiAmiHtmlImportResponse(BaseModel):
    """HTML 批量导入结果。"""

    created_count: int
    skipped_count: int
    items: list[IntelligenceResponse]
