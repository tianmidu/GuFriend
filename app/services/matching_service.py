"""Match published intelligence with user subscriptions."""

from datetime import datetime
from typing import List

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import IntelligenceItem
from app.models.subscription import Subscription
from app.utils.logger import logger


async def get_matched_time_range(
    db: AsyncSession,
    keyword: str,
) -> tuple[datetime | None, datetime | None]:
    result = await db.execute(
        select(func.min(Subscription.time_start), func.max(Subscription.time_end)).where(
            Subscription.sub_value == keyword,
            Subscription.is_active.is_(True),
        )
    )
    return result.one()


async def find_matched_users(
    db: AsyncSession,
    intelligence: IntelligenceItem,
) -> List[str]:
    """Return user ids whose active subscriptions match a published item.

    Matching is intentionally forgiving: every subscription value is checked
    against the item's structured fields and searchable text. This prevents AI
    parsing gaps, such as a product title containing "Azur Lane" while
    `ip_name` is empty, from causing missed pushes.
    """
    result = await db.execute(
        select(Subscription).where(
            Subscription.is_active.is_(True),
            _build_time_filter(intelligence),
        )
    )
    subs = result.scalars().all()
    if not subs:
        return []

    matched_user_ids: set[str] = set()
    for sub in subs:
        if _subscription_matches(intelligence, sub):
            matched_user_ids.add(str(sub.user_id))

    logger.info(
        f"[匹配] 情报「{intelligence.title[:30]}」匹配到 {len(matched_user_ids)} 个用户"
    )
    return list(matched_user_ids)


def _build_time_filter(intelligence: IntelligenceItem):
    """Filter subscriptions by release time range."""
    if intelligence.release_time is None:
        return and_(Subscription.time_start.is_(None), Subscription.time_end.is_(None))
    return and_(
        or_(Subscription.time_start.is_(None), Subscription.time_start <= intelligence.release_time),
        or_(Subscription.time_end.is_(None), Subscription.time_end >= intelligence.release_time),
    )


def _subscription_matches(intelligence: IntelligenceItem, sub: Subscription) -> bool:
    value = (sub.sub_value or "").strip().casefold()
    if not value:
        return False

    fields = {
        "ip": intelligence.ip_name or "",
        "character": intelligence.character_name or "",
        "shop": intelligence.shop_name or "",
    }
    sub_type = getattr(sub.sub_type, "value", sub.sub_type)
    direct_field = fields.get(str(sub_type))
    if direct_field and direct_field.strip().casefold() == value:
        return True

    return value in _searchable_text(intelligence)


def _searchable_text(intelligence: IntelligenceItem) -> str:
    parts = [
        intelligence.title,
        intelligence.description,
        intelligence.ip_name,
        intelligence.character_name,
        intelligence.shop_name,
        intelligence.product_type,
        intelligence.source_url,
    ]
    return " ".join(str(part) for part in parts if part).casefold()
