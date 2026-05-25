"""
API 公共依赖
------------
提供 FastAPI 依赖注入函数：数据库会话、当前用户认证等。
"""

import uuid

from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.models.admin import Admin
from app.models.user import User

# HTTP Bearer 安全方案 — 会让 Swagger UI 显示 Authorize 按钮
security_scheme = HTTPBearer()
optional_security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    从 Authorization 头部提取 JWT，解析出当前登录用户。

    使用 HTTPBearer 安全方案，Swagger UI 会自动显示 Authorize 🔒 按钮。
    """
    token = credentials.credentials if credentials else ""

    if not token:
        raise UnauthorizedException("认证令牌不能为空")

    try:
        payload = decode_access_token(token)
        user_id_str: str = payload.get("sub")
        if not user_id_str:
            raise UnauthorizedException("令牌格式无效")
        user_id = uuid.UUID(user_id_str)
    except JWTError:
        raise UnauthorizedException("令牌无效或已过期，请重新登录")
    except ValueError:
        raise UnauthorizedException("令牌格式无效")

    # 从数据库查找用户
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise UnauthorizedException("用户不存在")
    if not user.is_active:
        raise UnauthorizedException("账号已被禁用")

    return user


async def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """尝试解析当前用户；没有 token 时返回 None，用于公开接口的条件权限。"""
    if credentials is None:
        return None
    return await get_current_user(credentials=credentials, db=db)


async def get_current_admin(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Admin:
    """获取当前管理员身份。"""
    result = await db.execute(select(Admin).where(Admin.user_id == current_user.id))
    admin = result.scalar_one_or_none()
    if admin is None:
        raise ForbiddenException("需要管理员权限")
    return admin


def admin_has_permission(admin: Admin, permission: str) -> bool:
    """检查管理员是否拥有指定权限；超级管理员自动拥有全部权限。"""
    if admin.is_super_admin:
        return True
    return bool(admin.all_permissions.get(permission, False))


async def ensure_admin_permission(
    db: AsyncSession,
    user: User,
    permission: str,
) -> Admin:
    """在 service/API 中手动检查管理员权限，适合条件授权场景。"""
    result = await db.execute(select(Admin).where(Admin.user_id == user.id))
    admin = result.scalar_one_or_none()
    if admin is None or not admin_has_permission(admin, permission):
        raise ForbiddenException("权限不足")
    return admin


def require_admin_permission(permission: str) -> Callable:
    """FastAPI 依赖工厂：要求当前用户拥有某个管理员权限。"""
    async def dependency(admin: Admin = Depends(get_current_admin)) -> Admin:
        if not admin_has_permission(admin, permission):
            raise ForbiddenException("权限不足")
        return admin

    return dependency
