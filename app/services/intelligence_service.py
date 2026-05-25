"""
情报服务 — 情报入库、查询、状态管理
"""

import uuid
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.parser import AIParser, ParsedIntelligence
from app.core.exceptions import NotFoundException
from app.crawler.base import RawItem
from app.models.intelligence import IntelSource, IntelStatus, IntelligenceItem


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
    uid = uuid.UUID(item_id)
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
    uid = uuid.UUID(item_id)
    result = await db.execute(
        select(IntelligenceItem).where(IntelligenceItem.id == uid)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundException("情报不存在")

    # 仅更新传入的字段
    update_data = req.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(item, key, value)

    await db.flush()
    return item


async def update_intelligence_status(
    db: AsyncSession, item_id: str, status: IntelStatus
) -> IntelligenceItem:
    """更新情报状态（draft → published → archived）"""
    item = await get_intelligence(db, item_id)
    item.status = status
    await db.flush()

    # 发布时触发匹配 → 通知订阅用户
    if status == IntelStatus.PUBLISHED:
        from app.services.matching_service import find_matched_users
        from app.services.notification_service import create_notifications_for_intelligence

        user_ids = await find_matched_users(db, item)
        if user_ids:
            await create_notifications_for_intelligence(db, item, user_ids)

    return item
