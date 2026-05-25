"""
用户接口 — 个人信息查询和修改
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdateRequest
from app.services import admin_service, user_service

router = APIRouter(tags=["用户"])


@router.get("/me", response_model=UserResponse, summary="获取个人信息")
async def get_me(current_user: User = Depends(get_current_user)):
    """返回当前登录用户的完整信息"""
    return current_user


@router.get("/me/permissions", summary="获取当前用户权限")
async def get_my_permissions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """返回当前用户是否为管理员以及可用管理权限。"""
    return await admin_service.get_user_permissions(db, current_user)


@router.patch("/me", response_model=UserResponse, summary="更新个人信息")
async def update_me(
    req: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    更新当前用户的用户名/邮箱/密码
    所有字段可选，只更新传入的字段
    """
    updated_user = await user_service.update_user(
        db,
        current_user,
        username=req.username,
        email=req.email,
        password=req.password,
        old_password=req.old_password,
    )
    return updated_user
