"""
订阅相关 Pydantic Schema
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SubscriptionCreate(BaseModel):
    """新增订阅请求"""
    sub_type: str = Field(
        description="订阅类型：ip / character / shop / keyword"
    )
    sub_value: str = Field(
        min_length=1, max_length=100,
        description="订阅值，如 '原神' / '芙宁娜' / '米哈游旗舰店' / '生日系列'"
    )
    time_start: Optional[datetime] = Field(default=None, description="订阅起始时间")
    time_end: Optional[datetime] = Field(default=None, description="订阅结束时间")


class SubscriptionResponse(BaseModel):
    """订阅响应"""
    id: uuid.UUID
    sub_type: str
    sub_value: str
    is_active: bool
    time_start: Optional[datetime] = None
    time_end: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SubscriptionUpdate(BaseModel):
    """修改订阅请求 — 可切换启用/禁用"""
    is_active: bool = Field(description="是否启用此订阅")
