"""
管理员与用户管理服务
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.core.security import hash_password
from app.models.admin import Admin, AdminRole
from app.models.user import User
from app.utils.ids import parse_uuid


def _admin_response(admin: Admin, user: User) -> dict:
    return {
        "id": admin.id,
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "role": admin.role.value if hasattr(admin.role, "value") else admin.role,
        "permissions": admin.all_permissions,
        "is_super_admin": admin.is_super_admin,
        "created_at": admin.created_at,
    }


async def list_admins(db: AsyncSession) -> list[dict]:
    """列出所有管理员及其用户信息。"""
    result = await db.execute(
        select(Admin, User)
        .join(User, Admin.user_id == User.id)
        .order_by(Admin.created_at.desc())
    )
    return [_admin_response(admin, user) for admin, user in result.all()]


async def create_admin(
    db: AsyncSession,
    username: str,
    email: str,
    password: str,
    can_manage_intelligence: bool = True,
    can_manage_purchase: bool = True,
    can_push: bool = False,
) -> dict:
    """创建普通管理员账号。"""
    existing = await db.execute(
        select(User).where((User.username == username) | (User.email == email))
    )
    if existing.scalar_one_or_none():
        raise ConflictException("用户名或邮箱已存在")

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()

    admin = Admin(
        user_id=user.id,
        role=AdminRole.ADMIN,
        can_manage_intelligence=can_manage_intelligence,
        can_manage_purchase=can_manage_purchase,
        can_push=can_push,
    )
    db.add(admin)
    await db.flush()
    return _admin_response(admin, user)


async def delete_admin(db: AsyncSession, admin_id: str) -> None:
    """删除普通管理员身份，保留关联用户账号。"""
    uid = parse_uuid(admin_id, "管理员ID")
    result = await db.execute(select(Admin).where(Admin.id == uid))
    admin = result.scalar_one_or_none()
    if not admin:
        raise NotFoundException("管理员不存在")
    if admin.is_super_admin:
        raise BadRequestException("不能删除超级管理员")

    await db.delete(admin)
    await db.flush()


async def list_regular_users(db: AsyncSession) -> list[User]:
    """列出所有非管理员用户。"""
    admin_result = await db.execute(select(Admin.user_id))
    admin_ids = set(admin_result.scalars().all())

    user_result = await db.execute(select(User).order_by(User.created_at.desc()))
    return [user for user in user_result.scalars().all() if user.id not in admin_ids]


async def get_user_permissions(db: AsyncSession, user: User) -> dict:
    """返回用户管理员身份和权限。"""
    result = await db.execute(select(Admin).where(Admin.user_id == user.id))
    admin = result.scalar_one_or_none()
    if admin is None:
        return {"is_admin": False, "permissions": {}}
    return {"is_admin": True, "permissions": admin.all_permissions}
