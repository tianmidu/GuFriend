"""
用户相关 Pydantic Schema
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserResponse(BaseModel):
    """用户信息响应"""
    id: uuid.UUID  # UUID 类型 — 自动序列化为字符串
    username: str
    email: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}  # 允许从 ORM 对象构建


class UserUpdateRequest(BaseModel):
    """更新用户信息请求 — 所有字段可选"""
    username: Optional[str] = Field(
        default=None, min_length=2, max_length=50,
        description="新用户名"
    )
    email: Optional[EmailStr] = Field(default=None, description="新邮箱")
    password: Optional[str] = Field(
        default=None, min_length=6, max_length=128,
        description="新密码"
    )
    old_password: Optional[str] = Field(
        default=None, min_length=6, max_length=128,
        description="旧密码，仅修改密码时需要"
    )
