"""
管理员管理相关 Schema
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class AdminCreateRequest(BaseModel):
    """创建普通管理员请求"""

    username: str = Field(min_length=2, max_length=50)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    can_manage_intelligence: bool = True
    can_manage_purchase: bool = True
    can_push: bool = False


class AdminResponse(BaseModel):
    """管理员列表响应"""

    id: uuid.UUID
    user_id: uuid.UUID
    username: str
    email: str
    role: str
    permissions: dict
    is_super_admin: bool
    created_at: datetime
