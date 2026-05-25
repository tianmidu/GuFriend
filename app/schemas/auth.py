"""
认证相关 Pydantic Schema — 请求/响应验证
"""

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """注册请求"""
    username: str = Field(
        min_length=2, max_length=50,
        description="用户名，2-50字符"
    )
    email: EmailStr = Field(description="邮箱")
    password: str = Field(
        min_length=6, max_length=128,
        description="密码，6-128字符"
    )


class LoginRequest(BaseModel):
    """登录请求 — 用户名或邮箱均可"""
    account: str = Field(
        min_length=1, max_length=255,
        description="用户名 或 邮箱"
    )
    password: str = Field(description="密码")


class TokenResponse(BaseModel):
    """Token 响应"""
    access_token: str = Field(description="JWT 访问令牌")
    token_type: str = Field(default="bearer")
    user_id: str = Field(description="用户ID")
    username: str = Field(description="用户名")
