"""Intelligence service: parse, save, query, and publish intelligence items."""

import re
from typing import List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.parser import AIParser, ParsedIntelligence
from app.core.exceptions import BadRequestException, NotFoundException
from app.domain.crawler import RawItem
from app.models.intelligence import IntelSource, IntelStatus, IntelligenceItem
from app.utils.ids import parse_uuid


async def parse_and_save_batch(
    db: AsyncSession,
    raw_items: List[RawItem],
    parser: AIParser | None = None,
) -> List[IntelligenceItem]:
    """Parse raw crawler items and save them as draft intelligence."""
    if parser is None:
        parser = AIParser()

    parsed_list = await parser.parse_batch(raw_items)
    existing_keys = await _load_existing_duplicate_keys(db, parsed_list)
    batch_keys: set[str] = set()

    saved_items = []
    for parsed in parsed_list:
        keys = _duplicate_keys(parsed)
        if not keys:
            continue
        if keys & existing_keys or keys & batch_keys:
            continue

        item = await _save_one(db, parsed)
        saved_items.append(item)
        batch_keys.update(keys)

    return saved_items


async def _load_existing_duplicate_keys(
    db: AsyncSession,
    parsed_items: list[ParsedIntelligence],
) -> set[str]:
    """Load duplicate keys for a whole batch in one database query."""
    urls = [item.source_url for item in parsed_items if item.source_url]
    title_keys = [_normalize_title(item.title) for item in parsed_items if item.title]
    title_keys = [key for key in title_keys if key]

    conditions = []
    if urls:
        conditions.append(IntelligenceItem.source_url.in_(set(urls)))
    if title_keys:
        lowered_title = func.lower(IntelligenceItem.title)
        conditions.append(lowered_title.in_(set(title_keys)))
    if not conditions:
        return set()

    result = await db.execute(
        select(IntelligenceItem.source_url, IntelligenceItem.title).where(or_(*conditions))
    )
    keys: set[str] = set()
    for source_url, title in result.all():
        if source_url:
            keys.add(f"url:{source_url}")
        title_key = _normalize_title(title)
        if title_key:
            keys.add(f"title:{title_key}")
    return keys


def _duplicate_keys(parsed: ParsedIntelligence) -> set[str]:
    keys: set[str] = set()
    if parsed.source_url:
        keys.add(f"url:{parsed.source_url}")
    title_key = _normalize_title(parsed.title)
    if title_key:
        keys.add(f"title:{title_key}")
    return keys


def _normalize_title(title: str | None) -> str:
    if not title:
        return ""
    return re.sub(r"\s+", " ", title).strip().casefold()


async def _find_duplicate(db: AsyncSession, source_url: str) -> Optional[IntelligenceItem]:
    """Find duplicate intelligence by source URL."""
    if not source_url:
        return None
    result = await db.execute(
        select(IntelligenceItem).where(IntelligenceItem.source_url == source_url)
    )
    return result.scalar_one_or_none()


async def _save_one(db: AsyncSession, parsed: ParsedIntelligence) -> IntelligenceItem:
    """Save one parsed item as a draft, including low-confidence fallback data."""
    source_map = {
        "amiami": IntelSource.AMIAMI,
        "weibo": IntelSource.WEIBO,
        "bilibili": IntelSource.BILIBILI,
        "taobao": IntelSource.TAOBAO,
        "demo": IntelSource.MANUAL,
    }

    item = IntelligenceItem(
        title=parsed.title,
        description=parsed.title,
        images=parsed.images if parsed.images else None,
        source=source_map.get(parsed.platform, IntelSource.MANUAL),
        source_url=parsed.source_url,
        event_type=parsed.event_type,
        ip_name=parsed.ip_name,
        character_name=parsed.character_name,
        shop_name=parsed.shop_name,
        product_type=parsed.product_type,
        release_time=parsed.release_time,
        ai_parsed=(parsed.confidence > 0),
        ai_confidence=parsed.confidence,
        status=IntelStatus.DRAFT,
    )
    db.add(item)
    await db.flush()
    return item


async def list_intelligence(
    db: AsyncSession,
    status: str = "published",
    limit: int = 20,
    offset: int = 0,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> List[IntelligenceItem]:
    """List intelligence items by status."""
    sort_columns = {
        "created_at": IntelligenceItem.created_at,
        "release_time": IntelligenceItem.release_time,
        "source": IntelligenceItem.source,
    }
    if sort_by not in sort_columns:
        valid = ", ".join(sort_columns)
        raise BadRequestException(f"无效的排序字段: {sort_by}，有效值: {valid}")
    if sort_order not in {"asc", "desc"}:
        raise BadRequestException("排序方向必须是 asc 或 desc")

    sort_column = sort_columns[sort_by]
    order_clause = sort_column.asc() if sort_order == "asc" else sort_column.desc()
    tie_breaker = IntelligenceItem.created_at.desc()

    stmt = (
        select(IntelligenceItem)
        .where(IntelligenceItem.status == status)
        .order_by(order_clause, tie_breaker)
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def count_intelligence(db: AsyncSession, status: str = "published") -> int:
    """Count intelligence items by status."""
    stmt = select(func.count()).where(IntelligenceItem.status == status)
    result = await db.execute(stmt)
    return result.scalar() or 0


async def get_intelligence(db: AsyncSession, item_id: str) -> IntelligenceItem:
    """Get one intelligence item."""
    uid = parse_uuid(item_id, "情报ID")
    result = await db.execute(
        select(IntelligenceItem).where(IntelligenceItem.id == uid)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundException("情报不存在")
    return item


async def update_intelligence(db: AsyncSession, item_id: str, req) -> IntelligenceItem:
    """Update fields on an intelligence item."""
    item = await get_intelligence(db, item_id)
    update_data = req.model_dump(exclude_unset=True)
    status_value = update_data.pop("status", None)

    for key, value in update_data.items():
        setattr(item, key, value)

    if status_value is not None:
        try:
            status = IntelStatus(status_value)
        except ValueError:
            valid = ", ".join(item.value for item in IntelStatus)
            raise BadRequestException(f"无效的情报状态: {status_value}，有效值: {valid}")
        item = await update_intelligence_status(db, item_id, status)
    else:
        await db.flush()

    return item


def _status_value(status) -> str:
    """Handle SQLAlchemy returning either str or Enum values."""
    return getattr(status, "value", status)


async def update_intelligence_status(
    db: AsyncSession,
    item_id: str,
    status: IntelStatus,
) -> IntelligenceItem:
    """Update draft/published/archived status and create notifications on publish."""
    item = await get_intelligence(db, item_id)
    old_status = _status_value(item.status)
    item.status = status
    await db.flush()

    if old_status != IntelStatus.PUBLISHED.value and status == IntelStatus.PUBLISHED:
        from app.services.matching_service import find_matched_users
        from app.services.notification_service import create_notifications_for_intelligence

        user_ids = await find_matched_users(db, item)
        if user_ids:
            await create_notifications_for_intelligence(db, item, user_ids)

    return item
