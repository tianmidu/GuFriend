"""Intelligence service: parse, save, query, and publish intelligence items."""

import html as html_lib
import re
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.parser import AIParser, ParsedIntelligence
from app.core.exceptions import BadRequestException, NotFoundException
from app.domain.crawler import RawItem
from app.models.intelligence import IntelEventType, IntelSource, IntelStatus, IntelligenceItem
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


async def create_manual_intelligence(db: AsyncSession, req) -> IntelligenceItem:
    """Create a draft intelligence item from admin-provided data."""
    title = (req.title or "").strip()
    if not title:
        raise BadRequestException("情报标题不能为空")

    try:
        event_type = IntelEventType(req.event_type)
    except ValueError:
        valid = ", ".join(item.value for item in IntelEventType)
        raise BadRequestException(f"无效的事件类型: {req.event_type}，有效值: {valid}")

    item = IntelligenceItem(
        title=title,
        description=req.description,
        images=req.images if req.images else None,
        source=IntelSource.MANUAL,
        source_url=req.source_url,
        event_type=event_type,
        ip_name=req.ip_name,
        character_name=req.character_name,
        shop_name=req.shop_name,
        product_type=req.product_type,
        ai_parsed=False,
        ai_confidence=None,
        status=IntelStatus.DRAFT,
    )
    db.add(item)
    await db.flush()
    return item


async def import_amiami_html_as_drafts(db: AsyncSession, req) -> tuple[list[IntelligenceItem], int]:
    """Parse one user-provided AmiAmi product/search HTML and save one draft."""
    event_type = _parse_event_type(req.event_type) if req.event_type else _infer_event_type(req.html)
    candidates = _extract_amiami_candidates(req.html, req.ip_name)
    if not candidates:
        raise BadRequestException("没有从 HTML 中识别到 AmiAmi 商品链接或标题")
    candidates = candidates[:1]

    source_urls = [item["source_url"] for item in candidates if item.get("source_url")]
    existing_urls: set[str] = set()
    if source_urls:
        result = await db.execute(
            select(IntelligenceItem.source_url).where(IntelligenceItem.source_url.in_(set(source_urls)))
        )
        existing_urls = {url for url in result.scalars().all() if url}

    created: list[IntelligenceItem] = []
    skipped_count = 0
    seen_urls: set[str] = set()
    for candidate in candidates:
        source_url = candidate.get("source_url")
        if source_url and (source_url in existing_urls or source_url in seen_urls):
            skipped_count += 1
            continue
        if source_url:
            seen_urls.add(source_url)

        item = IntelligenceItem(
            title=candidate["title"],
            description=candidate.get("description"),
            images=candidate.get("images") or None,
            source=IntelSource.AMIAMI,
            source_url=source_url,
            event_type=event_type,
            ip_name=candidate.get("ip_name"),
            shop_name="AmiAmi",
            ai_parsed=False,
            ai_confidence=None,
            status=IntelStatus.DRAFT,
        )
        db.add(item)
        created.append(item)

    await db.flush()
    return created, skipped_count


def _parse_event_type(value: str) -> IntelEventType:
    try:
        return IntelEventType(value)
    except ValueError:
        valid = ", ".join(item.value for item in IntelEventType)
        raise BadRequestException(f"无效的事件类型: {value}，有效值: {valid}")


def _infer_event_type(raw_html: str) -> IntelEventType:
    """Infer a conservative event type from visible page text."""
    text = _clean_html_text(raw_html).casefold()
    if any(word in text for word in ["restock", "re-stock", "再販", "再贩", "补货"]):
        return IntelEventType.RESTOCK
    if any(word in text for word in ["collab", "collaboration", "联动", "聯動"]):
        return IntelEventType.COLLAB
    if any(word in text for word in ["popup", "pop-up", "快闪", "快閃"]):
        return IntelEventType.POPUP
    return IntelEventType.NEW_RELEASE


def _extract_amiami_candidates(raw_html: str, ip_name: str | None = None) -> list[dict]:
    """Extract product-ish AmiAmi links from a user-provided HTML document."""
    text = html_lib.unescape(raw_html or "")
    candidates: list[dict] = []

    anchor_pattern = re.compile(
        r"<a\b[^>]*href=[\"'](?P<href>[^\"']*(?:/eng/detail/|\?gcode=)[^\"']*)[\"'][^>]*>(?P<body>.*?)</a>",
        re.IGNORECASE | re.DOTALL,
    )
    for match in anchor_pattern.finditer(text):
        href = _absolute_amiami_url(match.group("href"))
        if not href:
            continue
        title = _clean_html_text(match.group("body")) or _title_near(text, match.start(), match.end())
        if not title:
            title = _title_from_url(href)
        candidates.append(
            {
                "title": title[:500],
                "description": title,
                "source_url": href,
                "images": _images_near(text, match.start(), match.end()),
                "ip_name": ip_name,
            }
        )

    if candidates:
        return candidates

    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
    page_title = _clean_html_text(title_match.group(1)) if title_match else ""
    canonical = _first_url(text)
    if page_title:
        return [
            {
                "title": page_title[:500],
                "description": page_title,
                "source_url": canonical,
                "images": _images_near(text, 0, min(len(text), 5000)),
                "ip_name": ip_name,
            }
        ]
    return []


def _absolute_amiami_url(href: str) -> str:
    if not href:
        return ""
    if href.startswith("//"):
        return f"https:{href}"
    if href.startswith("/"):
        return f"https://www.amiami.com{href}"
    if href.startswith("http"):
        return href
    return f"https://www.amiami.com/{href.lstrip('/')}"


def _clean_html_text(value: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", no_tags).strip()


def _title_near(text: str, start: int, end: int) -> str:
    window = text[max(0, start - 1000): min(len(text), end + 1000)]
    for pattern in [
        r"(?:title|alt|aria-label)=[\"']([^\"']{3,500})[\"']",
        r"<h[1-4][^>]*>(.*?)</h[1-4]>",
    ]:
        match = re.search(pattern, window, re.IGNORECASE | re.DOTALL)
        if match:
            return _clean_html_text(match.group(1))
    return ""


def _title_from_url(url: str) -> str:
    match = re.search(r"gcode=([^&]+)", url)
    if match:
        return f"AmiAmi 商品 {match.group(1)}"
    return "AmiAmi 商品"


def _images_near(text: str, start: int, end: int) -> list[str]:
    window = text[max(0, start - 1500): min(len(text), end + 1500)]
    images: list[str] = []
    for src in re.findall(r"<img\b[^>]*src=[\"']([^\"']+)[\"']", window, re.IGNORECASE):
        if not src or src.startswith("data:"):
            continue
        url = src
        if src.startswith("//"):
            url = f"https:{src}"
        elif src.startswith("/"):
            url = f"https://www.amiami.com{src}"
        if url not in images:
            images.append(url)
    return images[:5]


def _first_url(text: str) -> str | None:
    match = re.search(r"https://www\.amiami\.com/[^\"'\s<>]+", text)
    return match.group(0) if match else None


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
    now = datetime.now(timezone.utc)
    if old_status != IntelStatus.PUBLISHED.value and status == IntelStatus.PUBLISHED:
        item.published_at = item.published_at or now
    if old_status != IntelStatus.ARCHIVED.value and status == IntelStatus.ARCHIVED:
        item.archived_at = now
    await db.flush()

    if old_status != IntelStatus.PUBLISHED.value and status == IntelStatus.PUBLISHED:
        from app.services.matching_service import find_matched_users
        from app.services.notification_service import create_notifications_for_intelligence

        user_ids = await find_matched_users(db, item)
        if user_ids:
            await create_notifications_for_intelligence(db, item, user_ids)

    return item
