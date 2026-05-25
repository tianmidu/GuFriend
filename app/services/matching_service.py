"""
匹配引擎 — 情报 ↔ 用户订阅匹配
--------------------------------
当新情报入库时，查找所有匹配的用户订阅。

匹配规则（OR 逻辑）：
  情报的 ip_name      匹配  sub_type="ip" 的订阅
  情报的 character_name 匹配  sub_type="character" 的订阅
  情报的 shop_name     匹配  sub_type="shop" 的订阅
  关键词模糊匹配        匹配  sub_type="keyword" 的订阅

时间范围：取所有匹配用户的并集。
"""

from datetime import datetime
from typing import List

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import IntelligenceItem
from app.models.subscription import Subscription, SubscriptionType
from app.utils.logger import logger


async def get_matched_time_range(
    db: AsyncSession, keyword: str
) -> tuple[datetime | None, datetime | None]:
    """
    获取所有订阅了某关键词的用户时间范围取并集

    返回 (最早起始时间, 最晚终止时间)。
    None 表示无限制。
    """
    result = await db.execute(
        select(
            func.min(Subscription.time_start),
            func.max(Subscription.time_end),
        ).where(
            Subscription.sub_value == keyword,
            Subscription.is_active == True,
        )
    )
    min_start, max_end = result.one()
    return min_start, max_end


async def find_matched_users(
    db: AsyncSession, intelligence: IntelligenceItem
) -> List[str]:
    """
    查找与新情报匹配的用户 ID 列表

    参数：
        db: 数据库会话
        intelligence: 新入库的情报

    返回：
        匹配到的 user_id 列表（已去重）
    """
    conditions = []

    # 构建匹配条件 — 只匹配启用状态的订阅
    if intelligence.ip_name:
        conditions.append(
            (Subscription.sub_type == SubscriptionType.IP)
            & (Subscription.sub_value == intelligence.ip_name)
        )
    if intelligence.character_name:
        conditions.append(
            (Subscription.sub_type == SubscriptionType.CHARACTER)
            & (Subscription.sub_value == intelligence.character_name)
        )
    if intelligence.shop_name:
        conditions.append(
            (Subscription.sub_type == SubscriptionType.SHOP)
            & (Subscription.sub_value == intelligence.shop_name)
        )

    # 关键词模糊匹配 — 在情报标题和正文中搜索
    keyword_conds = await _build_keyword_conditions(db, intelligence)
    if keyword_conds:
        conditions.append(keyword_conds)

    if not conditions:
        logger.info(f"[匹配] 情报无匹配字段，跳过")
        return []

    time_filter = _build_time_filter(intelligence)

    # 执行查询
    stmt = (
        select(Subscription.user_id)
        .where(
            Subscription.is_active == True,
            or_(*conditions),
            time_filter,
        )
        .distinct()
    )

    result = await db.execute(stmt)
    user_ids = [row[0] for row in result.all()]

    logger.info(
        f"[匹配] 情报「{intelligence.title[:30]}」"
        f" 匹配到 {len(user_ids)} 个用户"
    )
    return user_ids


def _build_time_filter(intelligence: IntelligenceItem):
    """Build subscription time-range filter for a published intelligence item."""
    if intelligence.release_time is None:
        return and_(
            Subscription.time_start.is_(None),
            Subscription.time_end.is_(None),
        )
    return and_(
        or_(Subscription.time_start.is_(None), Subscription.time_start <= intelligence.release_time),
        or_(Subscription.time_end.is_(None), Subscription.time_end >= intelligence.release_time),
    )


async def _build_keyword_conditions(
    db: AsyncSession, intelligence: IntelligenceItem
):
    """
    构建关键词匹配条件

    检查所有活跃的关键词订阅，如果关键词出现在情报标题/正文中则匹配。
    """
    # 获取所有活跃的关键词订阅
    result = await db.execute(
        select(Subscription)
        .where(
            Subscription.sub_type == SubscriptionType.KEYWORD,
            Subscription.is_active == True,
        )
    )
    keyword_subs = result.scalars().all()

    if not keyword_subs:
        return None

    # 检查哪些关键词出现在情报中
    search_text = f"{intelligence.title} {intelligence.description or ''}"
    matched_sub_ids = []
    for sub in keyword_subs:
        if sub.sub_value.lower() in search_text.lower():
            matched_sub_ids.append(sub.id)

    if not matched_sub_ids:
        return None

    return Subscription.id.in_(matched_sub_ids)
