"""
API 公共依赖
------------
提供 FastAPI 依赖注入函数：数据库会话、当前用户认证等。
"""

import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import UnauthorizedException
from app.core.security import decode_access_token
from app.models.user import User

# HTTP Bearer 安全方案 — 会让 Swagger UI 显示 Authorize 按钮
security_scheme = HTTPBearer()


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
