"""Authentication API."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.services import user_service

router = APIRouter(tags=["auth"])


@router.post("/register", response_model=TokenResponse, summary="用户注册")
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    return await user_service.register_with_initial_interests(
        db,
        req.username,
        req.email,
        req.password,
        favorite_ip=req.favorite_ip,
        circle=req.circle,
        initial_keywords=req.initial_keywords,
    )


@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await user_service.login(db, req.account, req.password)


@router.post("/refresh", response_model=TokenResponse, summary="刷新 Token")
async def refresh_token(current_user: User = Depends(get_current_user)):
    token = create_access_token(str(current_user.id), current_user.username)
    return TokenResponse(
        access_token=token,
        user_id=str(current_user.id),
        username=current_user.username,
    )
