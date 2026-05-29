"""
用户服务 — 注册、登录、信息管理
"""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.admin import Admin, AdminRole
from app.models.subscription import Subscription
from app.models.user import User
from app.utils.ids import parse_uuid


def _token_response(user: User) -> dict:
    token = create_access_token(str(user.id), user.username)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user.id),
        "username": user.username,
    }


async def register(db: AsyncSession, username: str, email: str, password: str) -> dict:
    """
    用户注册
    - 检查用户名和邮箱是否已存在
    - 创建用户并返回 JWT Token
    """
    # 检查用户名是否已存在
    existing = await db.execute(select(User).where(User.username == username))
    if existing.scalar_one_or_none():
        raise ConflictException("用户名已被注册")

    # 检查邮箱是否已存在
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise ConflictException("邮箱已被注册")

    # 创建用户
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()

    # 生成 Token
    return _token_response(user)


async def _create_initial_subscriptions(
    db: AsyncSession,
    user: User,
    favorite_ip: str | None,
    circle: str | None,
    initial_keywords: list[str],
) -> None:
    items: list[tuple[str, str]] = []
    if favorite_ip and favorite_ip.strip():
        items.append(("ip", favorite_ip.strip()))
    if circle and circle.strip():
        items.append(("keyword", circle.strip()))
    for keyword in initial_keywords[:3]:
        value = str(keyword).strip()
        if value:
            items.append(("keyword", value))

    seen: set[tuple[str, str]] = set()
    for sub_type, value in items:
        key = (sub_type, value.casefold())
        if key in seen:
            continue
        seen.add(key)
        db.add(Subscription(user_id=user.id, sub_type=sub_type, sub_value=value))


async def register_with_initial_interests(
    db: AsyncSession,
    username: str,
    email: str,
    password: str,
    favorite_ip: str | None = None,
    circle: str | None = None,
    initial_keywords: list[str] | None = None,
) -> dict:
    data = await register(db, username, email, password)
    result = await db.execute(select(User).where(User.id == parse_uuid(data["user_id"], "用户ID")))
    user = result.scalar_one()
    await _create_initial_subscriptions(
        db,
        user,
        favorite_ip=favorite_ip,
        circle=circle,
        initial_keywords=initial_keywords or [],
    )
    await db.flush()
    return data


async def login(db: AsyncSession, account: str, password: str) -> dict:
    """
    用户登录
    - 支持用户名或邮箱登录
    - 验证密码后返回 JWT Token
    """
    # 按用户名或邮箱查找用户
    stmt = select(User).where(
        (User.username == account) | (User.email == account)
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise UnauthorizedException("用户名或密码错误")
    if not user.is_active:
        raise UnauthorizedException("账号已被禁用")

    # 验证密码
    if not verify_password(password, user.password_hash):
        raise UnauthorizedException("用户名或密码错误")

    # 生成 Token
    return _token_response(user)


async def get_user_by_id(db: AsyncSession, user_id: str) -> User:
    """根据 ID 查找用户"""
    uid = parse_uuid(user_id, "用户ID")
    result = await db.execute(select(User).where(User.id == uid))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundException("用户不存在")
    return user


async def update_user(
    db: AsyncSession,
    user: User,
    username: str | None = None,
    email: str | None = None,
    password: str | None = None,
    old_password: str | None = None,
) -> User:
    """
    更新用户信息
    - 可单独修改用户名/邮箱/密码
    """
    if username is not None:
        # 检查新用户名是否被占用
        existing = await db.execute(
            select(User).where(User.username == username, User.id != user.id)
        )
        if existing.scalar_one_or_none():
            raise ConflictException("用户名已被使用")
        user.username = username

    if email is not None:
        # 检查新邮箱是否被占用
        existing = await db.execute(
            select(User).where(User.email == email, User.id != user.id)
        )
        if existing.scalar_one_or_none():
            raise ConflictException("邮箱已被使用")
        user.email = email

    if password is not None:
        if not old_password:
            raise BadRequestException("修改密码需要提供旧密码")
        if not verify_password(old_password, user.password_hash):
            raise UnauthorizedException("旧密码错误")
        user.password_hash = hash_password(password)

    await db.flush()
    return user


async def create_admin_seed(db: AsyncSession) -> None:
    """
    创建管理员种子数据
    如果没有任何管理员，则自动创建一个超级管理员账号：
      用户名: admin
      邮箱: admin@gufriend.com
      密码: admin123456
    """
    # 检查是否已有管理员
    result = await db.execute(select(Admin).limit(1))
    if result.scalar_one_or_none():
        return  # 已有管理员，跳过

    # 检查 admin 用户是否已存在
    result = await db.execute(select(User).where(User.username == "admin"))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            username="admin",
            email="admin@gufriend.com",
            password_hash=hash_password("admin123456"),
        )
        db.add(user)
        await db.flush()

    # 创建管理员角色
    admin_role = Admin(
        user_id=user.id,  # UUID 对象，不用 str()
        role=AdminRole.SUPER_ADMIN,
        can_manage_intelligence=True,
        can_manage_purchase=True,
        can_push=True,
    )
    db.add(admin_role)
    await db.flush()
