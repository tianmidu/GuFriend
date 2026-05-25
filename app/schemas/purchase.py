"""
帮抢相关 Pydantic Schema
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PurchaseCreate(BaseModel):
    """提交帮抢请求"""
    product_name: str = Field(min_length=1, max_length=500, description="商品名称")
    product_url: Optional[str] = Field(default=None, description="商品链接")
    quantity: int = Field(default=1, ge=1, le=99, description="购买数量")
    contact_info: str = Field(min_length=1, max_length=255, description="联系方式（QQ/微信/手机）")
    notes: Optional[str] = Field(default=None, description="备注")
    intelligence_id: Optional[str] = Field(default=None, description="关联情报ID（可选）")


class PurchaseResponse(BaseModel):
    """帮抢记录响应"""
    id: uuid.UUID
    product_name: str
    product_url: Optional[str] = None
    quantity: int
    contact_info: str
    notes: Optional[str] = None
    status: str
    admin_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PurchaseStatusUpdate(BaseModel):
    """管理员修改帮抢状态"""
    status: str = Field(description="新状态: accepted / processing / completed / failed / cancelled")
    admin_notes: Optional[str] = Field(default=None, description="管理员备注")
