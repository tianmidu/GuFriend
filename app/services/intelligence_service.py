"""
情报服务 — 情报入库、查询、状态管理
"""

from typing import List, Optional

from sqlalchemy import func, select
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
    """
    批量处理原始采集数据：AI解析 → 去重 → 入库

    参数：
        db: 数据库会话
        raw_items: 爬虫产出的原始数据列表
        parser: AI解析器实例（可注入，方便测试）

    返回：
        新入库的 IntelligenceItem 列表
    """
    if parser is None:
        parser = AIParser()

    # 1. AI 解析
    parsed_list = await parser.parse_batch(raw_items)

    # 2. 去重 + 入库
    saved_items = []
    for parsed in parsed_list:
        # 检查是否已存在（按 source + source_url 去重）
        existing = await _find_duplicate(db, parsed.source_url)
        if existing:
            continue

        item = await _save_one(db, parsed)
        if item:
            saved_items.append(item)

    return saved_items


async def _find_duplicate(db: AsyncSession, source_url: str) -> Optional[IntelligenceItem]:
    """按 source_url 查重"""
    if not source_url:
        return None
    result = await db.execute(
        select(IntelligenceItem).where(IntelligenceItem.source_url == source_url)
    )
    return result.scalar_one_or_none()


async def _save_one(db: AsyncSession, parsed: ParsedIntelligence) -> IntelligenceItem | None:
    """保存单条解析结果到数据库"""
    # 跳过低置信度数据（< 0.3 的不入库）
    if parsed.confidence < 0.3:
        return None

    # 映射平台名到 IntelSource 枚举
    source_map = {
        "amiami": IntelSource.AMIAMI,
        "weibo": IntelSource.WEIBO,
        "bilibili": IntelSource.BILIBILI,
        "taobao": IntelSource.TAOBAO,
        "demo": IntelSource.MANUAL,
    }

    item = IntelligenceItem(
        title=parsed.title,
        description=parsed.title,  # 标题即概述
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
        status=IntelStatus.DRAFT,  # 新入库默认为草稿，等待审核
    )
    db.add(item)
    await db.flush()
    return item


async def list_intelligence(
    db: AsyncSession,
    status: str = "published",
    limit: int = 20,
    offset: int = 0,
) -> List[IntelligenceItem]:
    """查询情报列表"""
    stmt = (
        select(IntelligenceItem)
        .where(IntelligenceItem.status == status)
        .order_by(IntelligenceItem.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def count_intelligence(db: AsyncSession, status: str = "published") -> int:
    """统计指定状态的情报数量"""
    stmt = select(func.count()).where(IntelligenceItem.status == status)
    result = await db.execute(stmt)
    return result.scalar() or 0


async def get_intelligence(db: AsyncSession, item_id: str) -> IntelligenceItem:
    """查询单条情报"""
    uid = parse_uuid(item_id, "情报ID")
    result = await db.execute(
        select(IntelligenceItem).where(IntelligenceItem.id == uid)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundException("情报不存在")
    return item


async def update_intelligence(
    db: AsyncSession, item_id: str, req
) -> IntelligenceItem:
    """
    管理员修改情报
    req 为 IntelligenceUpdateRequest（Pydantic Model）
    """
    uid = parse_uuid(item_id, "情报ID")
    result = await db.execute(
        select(IntelligenceItem).where(IntelligenceItem.id == uid)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundException("情报不存在")

    update_data = req.model_dump(exclude_unset=True)
    status_value = update_data.pop("status", None)

    # 先更新普通字段，状态流转最后统一处理，避免绕过发布副作用。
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
    """兼容 SQLAlchemy 返回 str 或 Enum 的状态值。"""
    return getattr(status, "value", status)


async def update_intelligence_status(
    db: AsyncSession, item_id: str, status: IntelStatus
) -> IntelligenceItem:
    """更新情报状态（draft → published → archived）"""
    item = await get_intelligence(db, item_id)
    old_status = _status_value(item.status)
    item.status = status
    await db.flush()

    # 只有从非 published 切到 published 时才创建通知，避免重复发布重复通知。
    if old_status != IntelStatus.PUBLISHED.value and status == IntelStatus.PUBLISHED:
        from app.services.matching_service import find_matched_users
        from app.services.notification_service import create_notifications_for_intelligence

        user_ids = await find_matched_users(db, item)
        if user_ids:
            await create_notifications_for_intelligence(db, item, user_ids)

    return item
