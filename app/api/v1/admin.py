"""
管理员接口 — 管理员账号和普通用户管理
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin_permission
from app.schemas.admin import AdminCreateRequest, AdminResponse
from app.schemas.user import UserResponse
from app.services import admin_service

router = APIRouter(tags=["管理员"])


@router.get("/admins", response_model=list[AdminResponse], summary="管理员列表")
async def list_admins(
    _admin=Depends(require_admin_permission("admin")),
    db: AsyncSession = Depends(get_db),
):
    """超级管理员查看所有管理员。"""
    return await admin_service.list_admins(db)


@router.post("/admins", response_model=AdminResponse, summary="创建管理员")
async def create_admin(
    req: AdminCreateRequest,
    _admin=Depends(require_admin_permission("admin")),
    db: AsyncSession = Depends(get_db),
):
    """超级管理员创建普通管理员。"""
    return await admin_service.create_admin(
        db,
        username=req.username,
        email=req.email,
        password=req.password,
        can_manage_intelligence=req.can_manage_intelligence,
        can_manage_purchase=req.can_manage_purchase,
        can_push=req.can_push,
    )


@router.delete("/admins/{admin_id}", summary="删除管理员")
async def delete_admin(
    admin_id: str,
    _admin=Depends(require_admin_permission("admin")),
    db: AsyncSession = Depends(get_db),
):
    """超级管理员删除普通管理员。"""
    await admin_service.delete_admin(db, admin_id)
    return {"detail": "已删除"}


@router.get("/users", response_model=list[UserResponse], summary="普通用户列表")
async def list_regular_users(
    _admin=Depends(require_admin_permission("admin")),
    db: AsyncSession = Depends(get_db),
):
    """超级管理员查看所有普通用户。"""
    users = await admin_service.list_regular_users(db)
    return [UserResponse.model_validate(user) for user in users]
