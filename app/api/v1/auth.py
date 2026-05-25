"""
认证接口 — 注册、登录、Token 刷新
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.services import user_service

router = APIRouter(tags=["认证"])


@router.post("/register", response_model=TokenResponse, summary="用户注册")
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """注册新用户，成功后直接返回 Token（自动登录）"""
    return await user_service.register(db, req.username, req.email, req.password)


@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """使用用户名或邮箱登录，返回 JWT Token"""
    return await user_service.login(db, req.account, req.password)


@router.post("/refresh", response_model=TokenResponse, summary="刷新 Token")
async def refresh_token(
    current_user: User = Depends(get_current_user),
):
    """用当前 Token 换取新 Token（旧 Token 需在有效期内）"""
    token = create_access_token(str(current_user.id), current_user.username)
    return TokenResponse(
        access_token=token,
        user_id=str(current_user.id),
        username=current_user.username,
    )
