"""
订阅服务 — 用户订阅管理
"""

from datetime import datetime
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.subscription import Subscription, SubscriptionType
from app.models.user import User
from app.utils.ids import parse_uuid


async def create_subscription(
    db: AsyncSession,
    user: User,
    sub_type: str,
    sub_value: str,
    time_start: datetime | None = None,
    time_end: datetime | None = None,
) -> Subscription:
    """
    为用户新增一条订阅

    规则：
    - 同一用户不能重复订阅相同类型+相同值
    - sub_type 必须是合法的枚举值
    """
    # 校验类型
    if sub_type not in [t.value for t in SubscriptionType]:
        valid_types = ", ".join(t.value for t in SubscriptionType)
        raise BadRequestException(f"无效的订阅类型: {sub_type}，有效类型: {valid_types}")
    if time_start and time_end and time_start > time_end:
        raise BadRequestException("订阅起始时间不能晚于结束时间")

    # 查重
    existing = await db.execute(
        select(Subscription).where(
            Subscription.user_id == user.id,
            Subscription.sub_type == sub_type,
            Subscription.sub_value == sub_value,
        )
    )
    if existing.scalar_one_or_none():
        raise ConflictException(f"已订阅过 {sub_type}:{sub_value}")

    sub = Subscription(
        user_id=user.id,
        sub_type=sub_type,
        sub_value=sub_value,
        time_start=time_start,
        time_end=time_end,
    )
    db.add(sub)
    await db.flush()
    return sub


async def list_subscriptions(db: AsyncSession, user: User) -> List[Subscription]:
    """获取用户的所有订阅（按创建时间倒序）"""
    result = await db.execute(
        select(Subscription)
        .where(Subscription.user_id == user.id)
        .order_by(Subscription.created_at.desc())
    )
    return list(result.scalars().all())


async def list_active_search_keywords(db: AsyncSession) -> list[str]:
    """Return active subscription values used as crawler search keywords."""
    result = await db.execute(
        select(Subscription.sub_value)
        .where(
            Subscription.is_active.is_(True),
            Subscription.sub_value.is_not(None),
        )
        .order_by(Subscription.sub_value.asc())
    )
    keywords: list[str] = []
    seen: set[str] = set()
    for value in result.scalars().all():
        keyword = str(value).strip()
        key = keyword.casefold()
        if keyword and key not in seen:
            seen.add(key)
            keywords.append(keyword)
    return keywords


async def get_subscription(db: AsyncSession, user: User, sub_id: str) -> Subscription:
    """获取用户的单条订阅"""
    uid = parse_uuid(sub_id, "订阅ID")
    result = await db.execute(
        select(Subscription).where(
            Subscription.id == uid,
            Subscription.user_id == user.id,
        )
    )
    sub = result.scalar_one_or_none()
    if not sub:
        raise NotFoundException("订阅不存在")
    return sub


async def update_subscription(
    db: AsyncSession, user: User, sub_id: str, is_active: bool
) -> Subscription:
    """启用或禁用一条订阅"""
    sub = await get_subscription(db, user, sub_id)
    sub.is_active = is_active
    await db.flush()
    return sub


async def delete_subscription(db: AsyncSession, user: User, sub_id: str) -> None:
    """删除一条订阅"""
    sub = await get_subscription(db, user, sub_id)
    await db.delete(sub)
    await db.flush()
